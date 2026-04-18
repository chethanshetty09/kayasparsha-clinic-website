"""
WhatsApp Cloud API (Meta) — minimal helper for KayaSparsha clinic.

Docs: https://developers.facebook.com/docs/whatsapp/cloud-api

Environment variables required:
    WHATSAPP_PHONE_ID       e.g. 1234567890 (Phone Number ID from Meta)
    WHATSAPP_ACCESS_TOKEN   long-lived user or system-user token with
                            whatsapp_business_messaging permission
    WHATSAPP_API_VERSION    optional, defaults to "v20.0"
    WHATSAPP_DEFAULT_CC     optional, default country code if user omits, e.g. "91"

All functions are no-ops (return a shaped dict with ok=False) if credentials
are missing — so the booking API still succeeds and staff can follow up
manually while you're wiring up Meta.
"""

import os
import re
import logging
import requests

log = logging.getLogger(__name__)


def _cfg():
    return {
        'phone_id': os.environ.get('WHATSAPP_PHONE_ID', '').strip(),
        'token': os.environ.get('WHATSAPP_ACCESS_TOKEN', '').strip(),
        'version': os.environ.get('WHATSAPP_API_VERSION', 'v20.0').strip(),
        'default_cc': os.environ.get('WHATSAPP_DEFAULT_CC', '91').strip(),
    }


def normalize_phone(raw, default_cc=None):
    """
    Turn user input like "+91 98765 43210" or "9876543210" into the
    E.164-ish digits-only form Meta expects, e.g. "919876543210".
    """
    if not raw:
        return None
    digits = re.sub(r'\D', '', str(raw))
    if not digits:
        return None

    cc = (default_cc or _cfg()['default_cc']) or ''

    # Already has country code (10 digits = India NSN, so >10 likely includes CC)
    if len(digits) > 10:
        return digits

    # Looks like a local 10-digit number → prepend country code
    if cc and len(digits) == 10:
        return f'{cc}{digits}'

    return digits


def is_configured():
    cfg = _cfg()
    return bool(cfg['phone_id'] and cfg['token'])


def send_text(to_phone, body):
    """
    Send a plain-text WhatsApp message. Returns a dict:
        { 'ok': bool, 'status': int, 'data': ..., 'error': str|None }
    Never raises — failures are logged so the caller (appointment endpoint)
    can still succeed.
    """
    cfg = _cfg()
    if not is_configured():
        log.warning('WhatsApp Cloud API not configured; skipping send.')
        return {'ok': False, 'status': 0, 'data': None,
                'error': 'WhatsApp not configured (WHATSAPP_PHONE_ID / WHATSAPP_ACCESS_TOKEN missing).'}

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
        'text': {'preview_url': False, 'body': body[:4000]}
    }

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=10)
        data = None
        try:
            data = r.json()
        except ValueError:
            data = {'raw': r.text}

        if r.ok:
            return {'ok': True, 'status': r.status_code, 'data': data, 'error': None}

        err = (data or {}).get('error', {}).get('message') if isinstance(data, dict) else r.text
        log.error('WhatsApp send failed: %s %s', r.status_code, err)
        return {'ok': False, 'status': r.status_code, 'data': data, 'error': err or 'Unknown error'}

    except requests.RequestException as e:
        log.exception('WhatsApp request exception')
        return {'ok': False, 'status': 0, 'data': None, 'error': str(e)}


def build_confirmation_message(name, service_name, preferred_date=None, clinic_name=None, phone=None):
    """Friendly confirmation message template (plain text, template-free)."""
    clinic = clinic_name or os.environ.get('CLINIC_NAME', 'KayaSparsha Ayurvedic Wellness')
    contact = phone or os.environ.get('CLINIC_PHONE', '')

    lines = [
        f'🙏 Namaste {name},',
        '',
        f'Thank you for booking with {clinic}.',
        '',
        '📋 Appointment request received:',
        f'• Service: {service_name}',
    ]
    if preferred_date:
        lines.append(f'• Preferred date: {preferred_date}')
    lines += [
        '',
        'Our team will confirm the exact slot shortly via this WhatsApp thread or a call.',
    ]
    if contact:
        lines.append(f'For anything urgent, reach us at {contact}.')
    lines.append('')
    lines.append('— Team KayaSparsha 🌿')
    return '\n'.join(lines)


def send_appointment_confirmation(name, phone, service_name, preferred_date=None):
    """Convenience wrapper used by the /api/public/appointments endpoint."""
    body = build_confirmation_message(name, service_name, preferred_date)
    return send_text(phone, body)
