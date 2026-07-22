"""
WhatsApp Cloud API (Meta) — message helper for KayaSparsha Ayurvedic Clinic.

Docs: https://developers.facebook.com/docs/whatsapp/cloud-api

Environment variables required:
    WHATSAPP_PHONE_ID       Phone Number ID from Meta Business (e.g. 1234567890)
    WHATSAPP_ACCESS_TOKEN   Long-lived user or system-user token with
                            whatsapp_business_messaging permission
    WHATSAPP_API_VERSION    Optional — defaults to "v20.0"
    WHATSAPP_DEFAULT_CC     Optional — default country code, e.g. "91" for India

    CLINIC_NAME             Display name for the clinic (default: KayaSparsha Ayurvedic Wellness)
    CLINIC_PHONE            Clinic contact number shown in messages
    CLINIC_WEBSITE          Clinic website shown in cancellation messages

All send functions return a shaped dict { ok, status, data, error } and never
raise — so booking/cancellation APIs still succeed if WhatsApp is down or
credentials are missing.
"""

import os
import re
import logging
import requests
from datetime import datetime

log = logging.getLogger(__name__)


# ── Configuration ──────────────────────────────────────────────────────────────

def _cfg():
    return {
        'phone_id':  os.environ.get('WHATSAPP_PHONE_ID', '').strip(),
        'token':     os.environ.get('WHATSAPP_ACCESS_TOKEN', '').strip(),
        'version':   os.environ.get('WHATSAPP_API_VERSION', 'v20.0').strip(),
        'default_cc': os.environ.get('WHATSAPP_DEFAULT_CC', '91').strip(),
    }

def _clinic():
    return {
        'name':    os.environ.get('CLINIC_NAME', 'KayaSparsha Ayurvedic Wellness'),
        'phone':   os.environ.get('CLINIC_PHONE', '').strip(),
        'website': os.environ.get('CLINIC_WEBSITE', 'www.kayasparsha.in').strip(),
        'doctor':  os.environ.get('CLINIC_DOCTOR', 'Dr. Shruthi Shetty').strip(),
        'address': os.environ.get('CLINIC_ADDRESS', 'Kengeri, Bangalore').strip(),
    }


# ── Utilities ──────────────────────────────────────────────────────────────────

def normalize_phone(raw, default_cc=None):
    """
    Convert user input like "+91 98765 43210" or "9876543210" into the
    E.164-style digits-only form Meta expects, e.g. "919876543210".
    """
    if not raw:
        return None
    digits = re.sub(r'\D', '', str(raw))
    if not digits:
        return None

    cc = (default_cc or _cfg()['default_cc']) or ''

    # Already has country code (>10 digits likely includes CC)
    if len(digits) > 10:
        return digits

    # Local 10-digit number → prepend country code
    if cc and len(digits) == 10:
        return f'{cc}{digits}'

    return digits


def is_configured():
    """Return True if WhatsApp Cloud API credentials are set."""
    cfg = _cfg()
    return bool(cfg['phone_id'] and cfg['token'])


def _fmt_date(date_str: str) -> str:
    """
    Format 'YYYY-MM-DD' → 'Friday, 18 July 2026'.
    Falls back to the raw string if parsing fails.
    """
    if not date_str:
        return ''
    try:
        d = datetime.strptime(date_str.strip(), '%Y-%m-%d')
        return d.strftime('%A, %-d %B %Y')   # Linux — %-d removes leading zero
    except ValueError:
        try:
            d = datetime.strptime(date_str.strip(), '%Y-%m-%d')
            return d.strftime('%A, %d %B %Y')
        except Exception:
            return date_str


def _fmt_time(time_str: str) -> str:
    """
    Format 'HH:MM' (24-hr) → '10:30 AM'.
    Falls back to the raw string if parsing fails.
    """
    if not time_str:
        return ''
    try:
        t = datetime.strptime(time_str.strip(), '%H:%M')
        return t.strftime('%I:%M %p').lstrip('0')   # '10:30 AM' / '8:00 AM'
    except Exception:
        return time_str


# ── Core send ──────────────────────────────────────────────────────────────────

def send_text(to_phone: str, body: str) -> dict:
    """
    Send a plain-text WhatsApp message via Meta Cloud API.

    Returns:
        { 'ok': bool, 'status': int, 'data': dict|None, 'error': str|None }

    Never raises — failures are logged so the caller can still succeed.
    """
    cfg = _cfg()
    if not is_configured():
        log.warning('WhatsApp Cloud API not configured — skipping send.')
        return {
            'ok': False, 'status': 0, 'data': None,
            'error': 'WhatsApp not configured (WHATSAPP_PHONE_ID / WHATSAPP_ACCESS_TOKEN missing).'
        }

    to = normalize_phone(to_phone)
    if not to:
        return {'ok': False, 'status': 0, 'data': None, 'error': 'Invalid phone number.'}

    url = f'https://graph.facebook.com/{cfg["version"]}/{cfg["phone_id"]}/messages'
    headers = {
        'Authorization': f'Bearer {cfg["token"]}',
        'Content-Type': 'application/json',
    }
    payload = {
        'messaging_product': 'whatsapp',
        'to': to,
        'type': 'text',
        'text': {'preview_url': False, 'body': body[:4096]},
    }

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=10)
        data = None
        try:
            data = r.json()
        except ValueError:
            data = {'raw': r.text}

        if r.ok:
            log.info('WhatsApp sent to %s — %s chars', to, len(body))
            return {'ok': True, 'status': r.status_code, 'data': data, 'error': None}

        err = (data or {}).get('error', {}).get('message') if isinstance(data, dict) else r.text
        log.error('WhatsApp send failed (%s): %s', r.status_code, err)
        return {'ok': False, 'status': r.status_code, 'data': data, 'error': err or 'Unknown error'}

    except requests.RequestException as exc:
        log.exception('WhatsApp request exception for %s', to)
        return {'ok': False, 'status': 0, 'data': None, 'error': str(exc)}


# ── Message builders ───────────────────────────────────────────────────────────

def build_enquiry_received_message(name: str, service_name: str, preferred_date: str = None) -> str:
    """
    Sent immediately when a patient submits the public enquiry / booking form.
    This is a 'received' acknowledgement — the actual time isn't confirmed yet.
    """
    c = _clinic()
    lines = [
        f'🙏 Namaste {name},',
        '',
        f'Thank you for reaching out to *{c["name"]}*.',
        '',
        '*We have received your appointment request:*',
        f'• Service: {service_name}',
    ]
    if preferred_date:
        lines.append(f'• Preferred date / time: {preferred_date}')
    lines += [
        '',
        'Our team will confirm your exact slot shortly. '
        'We will call or message you on this number.',
        '',
    ]
    if c['phone']:
        lines.append(f'For anything urgent, reach us at *{c["phone"]}*.')
    lines += [
        '',
        f'— {c["doctor"]} & Team KayaSparsha 🌿',
    ]
    return '\n'.join(lines)


def build_booking_confirmed_message(
    name: str,
    service_name: str,
    date: str,
    time: str,
    additional_services: list[str] = None,
    notes: str = '',
) -> str:
    """
    Sent when a receptionist/admin confirms and schedules the patient into a slot.
    This message carries the definitive date and time.
    """
    c = _clinic()
    formatted_date = _fmt_date(date)
    formatted_time = _fmt_time(time)

    lines = [
        f'✅ Namaste {name},',
        '',
        f'Your appointment at *{c["name"]}* is *confirmed*.',
        '',
        '━━━━━━━━━━━━━━━━━━━━',
        f'📅 Date    : {formatted_date}',
        f'⏰ Time    : {formatted_time}',
        f'💆 Service : {service_name}',
    ]

    if additional_services:
        for svc in additional_services:
            lines.append(f'            + {svc}')

    lines += [
        '━━━━━━━━━━━━━━━━━━━━',
        '',
        '📍 *KayaSparsha Ayurvedic Wellness*',
        f'   {c["address"]}',
        '',
        '💡 *Before your visit:*',
        '  • Please arrive 10 minutes early.',
        '  • Avoid heavy meals at least 1 hour before the session.',
        '  • Wear comfortable, loose-fitting clothes.',
    ]

    if notes:
        lines += ['', f'📝 Note from our team: _{notes}_']

    lines += ['']

    if c['phone']:
        lines.append(f'To reschedule or cancel, call us at *{c["phone"]}*.')

    lines += [
        '',
        f'We look forward to seeing you! 🌿',
        '',
        f'— {c["doctor"]} & Team KayaSparsha',
    ]
    return '\n'.join(lines)


def build_reschedule_message(
    name: str,
    service_name: str,
    old_date: str,
    old_time: str,
    new_date: str,
    new_time: str,
) -> str:
    """
    Sent when a receptionist/admin reschedules a booked slot to a new date/time.
    """
    c = _clinic()
    lines = [
        f'📅 Namaste {name},',
        '',
        f'Your appointment at *{c["name"]}* has been *rescheduled*.',
        '',
        '━━━━━━━━━━━━━━━━━━━━',
    ]
    if old_date or old_time:
        old_d = _fmt_date(old_date) if old_date else '—'
        old_t = _fmt_time(old_time) if old_time else '—'
        lines += [
            f'~~Old date : {old_d}~~',
            f'~~Old time : {old_t}~~',
            '',
        ]
    lines += [
        f'📅 New Date : *{_fmt_date(new_date)}*',
        f'⏰ New Time : *{_fmt_time(new_time)}*',
        f'💆 Service  : {service_name}',
        '━━━━━━━━━━━━━━━━━━━━',
        '',
        '📍 *KayaSparsha Ayurvedic Wellness*',
        f'   {c["address"]}',
        '',
    ]
    if c['phone']:
        lines.append(f'If the new slot doesn\'t work for you, call us at *{c["phone"]}* and we\'ll find another time.')
    lines += [
        '',
        f'— {c["doctor"]} & Team KayaSparsha 🌿',
    ]
    return '\n'.join(lines)


def build_cancellation_message(
    name: str,
    service_name: str,
    date: str = '',
    time: str = '',
) -> str:
    """
    Sent when an appointment slot or enquiry is cancelled by staff.
    """
    c = _clinic()
    lines = [
        f'🙏 Namaste {name},',
        '',
        f'Your appointment at *{c["name"]}* has been *cancelled*.',
        '',
    ]
    if date or time:
        lines.append('*Cancelled appointment:*')
        if date:
            lines.append(f'• Date    : {_fmt_date(date)}')
        if time:
            lines.append(f'• Time    : {_fmt_time(time)}')
        lines.append(f'• Service : {service_name}')
        lines.append('')

    lines += [
        'We\'re sorry for any inconvenience.',
        '',
    ]
    if c['phone']:
        lines.append(f'To book a new appointment, call us at *{c["phone"]}*')
    if c['website']:
        lines.append(f'or visit *{c["website"]}*')
    lines += [
        '',
        f'— Team KayaSparsha 🌿',
    ]
    return '\n'.join(lines)


# ── Convenience wrappers ───────────────────────────────────────────────────────

def send_appointment_confirmation(
    name: str,
    phone: str,
    service_name: str,
    preferred_date: str = None,
) -> dict:
    """
    Wrapper used by the public enquiry endpoint /api/public/appointments.
    Sends an 'enquiry received' acknowledgement (slot not yet confirmed).
    """
    body = build_enquiry_received_message(name, service_name, preferred_date)
    return send_text(phone, body)


def send_slot_booked(
    name: str,
    phone: str,
    service_name: str,
    date: str,
    time: str,
    additional_services: list[str] = None,
    notes: str = '',
) -> dict:
    """
    Send confirmed-slot WhatsApp when receptionist/admin books a patient into a slot.
    """
    body = build_booking_confirmed_message(
        name, service_name, date, time, additional_services, notes
    )
    return send_text(phone, body)


def send_slot_rescheduled(
    name: str,
    phone: str,
    service_name: str,
    old_date: str,
    old_time: str,
    new_date: str,
    new_time: str,
) -> dict:
    """
    Send reschedule WhatsApp when a booked slot's date/time is changed by staff.
    """
    body = build_reschedule_message(name, service_name, old_date, old_time, new_date, new_time)
    return send_text(phone, body)


def send_slot_cancelled(
    name: str,
    phone: str,
    service_name: str,
    date: str = '',
    time: str = '',
) -> dict:
    """
    Send cancellation WhatsApp when a slot or enquiry is cancelled.
    """
    body = build_cancellation_message(name, service_name, date, time)
    return send_text(phone, body)
