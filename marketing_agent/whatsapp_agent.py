"""
KayaSparsha Marketing Agent — WhatsApp Business Automation
Handles broadcasts, auto-replies, lead qualification, and appointment booking.
"""
import requests
import json
import config

WA_BASE = 'https://graph.facebook.com/v21.0'


# ── Send messages ────────────────────────────────────────────────────────────

def send_whatsapp_message(to: str, text: str) -> dict:
    """
    Send a text message via WhatsApp Business API.
    `to`: phone number with country code, no +  (e.g. '919606209376')
    """
    payload = {
        'messaging_product': 'whatsapp',
        'to':    to,
        'type':  'text',
        'text':  {'body': text, 'preview_url': False},
    }
    res = requests.post(
        f'{WA_BASE}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages',
        json=payload,
        headers={
            'Authorization': f'Bearer {config.WHATSAPP_ACCESS_TOKEN}',
            'Content-Type':  'application/json',
        }
    )
    result = res.json()
    success = 'messages' in result
    if not success:
        print(f'[WA] Send failed to {to}: {result}')
    return {'success': success, 'result': result}


def send_whatsapp_template(to: str, template_name: str, lang: str = 'en', components: list = None) -> dict:
    """
    Send an approved WhatsApp template message.
    Required for first contact / broadcast to non-initiated chats.
    """
    payload = {
        'messaging_product': 'whatsapp',
        'to':   to,
        'type': 'template',
        'template': {
            'name':     template_name,
            'language': {'code': lang},
        }
    }
    if components:
        payload['template']['components'] = components

    res = requests.post(
        f'{WA_BASE}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages',
        json=payload,
        headers={
            'Authorization': f'Bearer {config.WHATSAPP_ACCESS_TOKEN}',
            'Content-Type':  'application/json',
        }
    )
    result = res.json()
    return {'success': 'messages' in result, 'result': result}


def broadcast_wellness_tip(phone_numbers: list[str], message_text: str) -> dict:
    """
    Send a wellness tip broadcast to all opted-in numbers.
    Uses the 'wellness_tip' approved template — set up once in Meta Business Suite.
    In production: rate-limit to ~80 messages/sec.
    """
    results = {'sent': 0, 'failed': 0, 'errors': []}

    for phone in phone_numbers:
        # Use template for first-contact; free-form for 24h window re-engagements
        result = send_whatsapp_template(
            to=phone,
            template_name='kaya_wellness_weekly',
            lang='en',
            components=[{
                'type': 'body',
                'parameters': [{'type': 'text', 'text': message_text[:1000]}]
            }]
        )
        if result['success']:
            results['sent'] += 1
        else:
            results['failed'] += 1
            results['errors'].append({'phone': phone, 'error': str(result['result'])})

    print(f'[WA Broadcast] Sent: {results["sent"]}, Failed: {results["failed"]}')
    return results


# ── Webhook handler ──────────────────────────────────────────────────────────

def parse_incoming_webhook(body: dict) -> list[dict]:
    """
    Parse a WhatsApp webhook payload.
    Returns list of message dicts: { from, text, type, timestamp, message_id }
    """
    messages = []
    for entry in body.get('entry', []):
        for change in entry.get('changes', []):
            value = change.get('value', {})
            for msg in value.get('messages', []):
                messages.append({
                    'from':       msg.get('from'),
                    'message_id': msg.get('id'),
                    'timestamp':  msg.get('timestamp'),
                    'type':       msg.get('type'),
                    'text':       msg.get('text', {}).get('body', '') if msg.get('type') == 'text' else '',
                    'button':     msg.get('button', {}).get('text', '') if msg.get('type') == 'button' else '',
                })
    return messages


# ── Lead qualification flow ──────────────────────────────────────────────────

# Simple in-memory state for multi-turn conversations.
# In production: use Redis for persistence across restarts.
_lead_state: dict[str, dict] = {}

QUALIFICATION_FLOW = [
    {
        'step':    'concern',
        'message': '🙏 Thank you for reaching out to KayaSparsha!\n\nTo help you better, could you share your main health concern? (e.g. back pain, stress, skin issue, weight, general wellness)',
    },
    {
        'step':    'availability',
        'message': 'Got it! We have treatments that can definitely help with that 🌿\n\nWhat days/times work best for you? (Morning 8am–12pm / Afternoon 12pm–5pm / Evening 5pm–8pm)',
    },
    {
        'step':    'complete',
        'message': 'Wonderful! Our receptionist will reach out within 2 hours to confirm your appointment 📅\n\nYou can also book directly here: https://kayasparshaclinic.com/contact#appointment\n\n*– Team KayaSparsha, Kengeri Bangalore* 🌿',
    },
]


def handle_incoming_message(from_number: str, message_text: str) -> str | None:
    """
    Process an incoming WhatsApp message through the qualification flow.
    Returns the reply text to send, or None if no reply needed.
    """
    from content_generator import generate_whatsapp_dm_reply, classify_lead_intent

    state = _lead_state.get(from_number, {'step': 0, 'data': {}})

    # Classify intent
    classification = classify_lead_intent(message_text)

    if classification.get('is_spam'):
        return None

    intent = classification.get('intent', '')
    score  = classification.get('score', 'cold')

    # Save lead to backend immediately if hot
    if score == 'hot' or intent == 'booking_intent':
        _save_lead_to_backend(
            name=from_number,
            phone=from_number,
            source='whatsapp',
            health_concern=classification.get('health_concern', message_text[:200]),
            lead_score=score,
        )

    # Qualification flow for warm/cold leads
    step = state['step']

    if step < len(QUALIFICATION_FLOW):
        flow_item = QUALIFICATION_FLOW[step]
        state['step'] = step + 1
        state['data'][flow_item['step']] = message_text
        _lead_state[from_number] = state

        # Final step: save to backend
        if step == len(QUALIFICATION_FLOW) - 1:
            _save_lead_to_backend(
                name=from_number,
                phone=from_number,
                source='whatsapp',
                health_concern=state['data'].get('concern', message_text),
                preferred_time=state['data'].get('availability', ''),
                lead_score=score,
            )

        return flow_item['message']

    # Beyond flow: use Claude for free-form reply
    reply = generate_whatsapp_dm_reply(
        message_text,
        patient_context={'state': state['data'], 'score': score}
    )
    return reply


def _save_lead_to_backend(
    name: str, phone: str, source: str,
    health_concern: str = '', preferred_time: str = '',
    lead_score: str = 'warm'
):
    """Push lead to the clinic's existing /api/public/appointments endpoint."""
    try:
        res = requests.post(
            f'{config.CLINIC_API_URL}/public/appointments',
            json={
                'name':    name or phone,
                'phone':   phone,
                'source':  source,
                'message': f'[{lead_score.upper()} LEAD] {health_concern}. Preferred time: {preferred_time}',
                'service': health_concern[:100],
            },
            timeout=10,
        )
        if res.status_code in (200, 201):
            print(f'[LEAD] Saved to backend: {phone} ({lead_score})')
        else:
            print(f'[LEAD] Backend save failed: {res.status_code} {res.text[:200]}')
    except Exception as e:
        print(f'[LEAD] Backend save error: {e}')


# ── Appointment reminder ─────────────────────────────────────────────────────

def send_appointment_reminder(phone: str, patient_name: str, date: str, time: str, treatment: str):
    """Send a 24h appointment reminder via WhatsApp."""
    message = (
        f"🌿 *Appointment Reminder — KayaSparsha*\n\n"
        f"Dear {patient_name},\n\n"
        f"This is a friendly reminder about your appointment:\n"
        f"📅 *Date:* {date}\n"
        f"🕐 *Time:* {time}\n"
        f"💆 *Treatment:* {treatment}\n\n"
        f"📍 KayaSparsha Wellness, Kengeri Satellite Town, Bangalore\n\n"
        f"Please arrive 10 minutes early. If you need to reschedule, reply to this message.\n\n"
        f"*– Dr. Shruthi Shetty & Team KayaSparsha* 🙏"
    )
    return send_whatsapp_message(phone, message)


def send_post_visit_followup(phone: str, patient_name: str, treatment: str):
    """Send a post-visit satisfaction + review request."""
    message = (
        f"🌿 Dear {patient_name},\n\n"
        f"Thank you for visiting KayaSparsha for your *{treatment}* session!\n\n"
        f"We'd love to know how your experience was. Could you spare 30 seconds to leave us a Google review?\n"
        f"👉 https://g.page/r/kayasparsha/review\n\n"
        f"Your feedback helps us serve you and others better 🙏\n\n"
        f"For your next appointment, reply *BOOK* or visit kayasparshaclinic.com\n\n"
        f"*– Dr. Shruthi Shetty & Team KayaSparsha*"
    )
    return send_whatsapp_message(phone, message)


def get_opted_in_numbers() -> list[str]:
    """
    Fetch opted-in WhatsApp numbers from the clinic backend.
    In production: maintain a separate opt-in table. This queries existing patients.
    """
    try:
        res = requests.get(
            f'{config.CLINIC_API_URL}/patients',
            headers={'Authorization': f'Bearer {config.CLINIC_API_TOKEN}'},
            timeout=10,
        )
        if res.ok:
            patients = res.json().get('patients', [])
            # Only include patients who have a phone and have opted in
            return [
                p['phone'] for p in patients
                if p.get('phone') and p.get('whatsapp_optin', True)
            ]
    except Exception as e:
        print(f'[WA] Could not fetch opt-in list: {e}')
    return []
