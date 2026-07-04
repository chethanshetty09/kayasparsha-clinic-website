"""
KayaSparsha Marketing Agent — Webhook Server
Receives incoming WhatsApp and Instagram DM webhooks and routes them
through the lead qualification and auto-reply engine.

Deploy alongside (or separately from) the main clinic Flask app.
Default port: 5001  (main app runs on 5000)

Endpoints:
  GET  /webhook          → Meta webhook verification challenge
  POST /webhook          → Incoming WhatsApp + Instagram messages
  POST /webhook/status   → Delivery status updates (logged only)
"""

import hashlib
import hmac
import json
import logging
from flask import Flask, request, jsonify
import config
from whatsapp_agent import (
    parse_incoming_webhook,
    handle_incoming_message,
    send_whatsapp_message,
)
from instagram_poster import send_instagram_dm, get_instagram_conversations

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [webhook] %(levelname)s — %(message)s',
)
logger = logging.getLogger('kaya_webhook')

app = Flask(__name__)


# ── Signature verification ────────────────────────────────────────────────────

def _verify_meta_signature(request_body: bytes, signature_header: str) -> bool:
    """
    Verify that the webhook payload came from Meta using HMAC-SHA256.
    NEVER skip this in production — an unverified webhook is a security hole.
    """
    if not config.WHATSAPP_APP_SECRET:
        # Log a loud warning instead of silently allowing through
        logger.warning(
            'WHATSAPP_APP_SECRET not set — webhook signature verification is DISABLED. '
            'Set this in .env before going to production.'
        )
        return True   # Allow only in dev; set the secret in prod

    if not signature_header or not signature_header.startswith('sha256='):
        logger.warning('Missing or malformed X-Hub-Signature-256 header')
        return False

    expected = hmac.new(
        config.WHATSAPP_APP_SECRET.encode('utf-8'),
        request_body,
        hashlib.sha256,
    ).hexdigest()

    provided = signature_header[len('sha256='):]
    return hmac.compare_digest(expected, provided)


# ── WhatsApp / Instagram webhook endpoint ─────────────────────────────────────

@app.get('/webhook')
def webhook_verify():
    """
    Meta webhook verification (GET).
    Meta sends hub.challenge during webhook setup — echo it back.
    """
    mode      = request.args.get('hub.mode')
    token     = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')

    if mode == 'subscribe' and token == config.WEBHOOK_VERIFY_TOKEN:
        logger.info('Webhook verified successfully.')
        return challenge, 200

    logger.warning(f'Webhook verification failed. Token: {token}')
    return 'Forbidden', 403


@app.post('/webhook')
def webhook_receive():
    """
    Meta webhook receiver (POST).
    Handles WhatsApp messages and Instagram DM messages.
    """
    # Verify signature
    signature = request.headers.get('X-Hub-Signature-256', '')
    if not _verify_meta_signature(request.get_data(), signature):
        logger.warning('Webhook signature verification failed')
        return jsonify({'error': 'Invalid signature'}), 403

    body = request.get_json(silent=True) or {}
    logger.debug(f'Webhook payload: {json.dumps(body)[:500]}')

    object_type = body.get('object')

    # ── WhatsApp messages ────────────────────────────────────────────────────
    if object_type == 'whatsapp_business_account':
        messages = parse_incoming_webhook(body)
        for msg in messages:
            if msg['type'] != 'text' or not msg['text']:
                continue
            from_number = msg['from']
            text        = msg['text']
            logger.info(f'WA message from {from_number}: {text[:80]}')

            try:
                reply = handle_incoming_message(from_number, text)
                if reply:
                    send_whatsapp_message(from_number, reply)
                    logger.info(f'WA reply sent to {from_number}')
            except Exception as e:
                logger.error(f'WA reply error for {from_number}: {e}', exc_info=True)

    # ── Instagram DM messages ─────────────────────────────────────────────────
    elif object_type == 'instagram':
        for entry in body.get('entry', []):
            for messaging in entry.get('messaging', []):
                sender_id = messaging.get('sender', {}).get('id')
                message   = messaging.get('message', {})
                text      = message.get('text', '')

                if not sender_id or not text:
                    continue

                logger.info(f'IG DM from {sender_id}: {text[:80]}')

                try:
                    from content_generator import generate_whatsapp_dm_reply
                    reply = generate_whatsapp_dm_reply(
                        incoming_message=text,
                        patient_context={'source': 'instagram_dm'}
                    )
                    send_instagram_dm(sender_id, reply)
                    logger.info(f'IG DM reply sent to {sender_id}')
                except Exception as e:
                    logger.error(f'IG DM reply error for {sender_id}: {e}', exc_info=True)

    return jsonify({'status': 'ok'}), 200


@app.post('/webhook/status')
def webhook_status():
    """Delivery status updates — log and acknowledge."""
    body = request.get_json(silent=True) or {}
    logger.info(f'Status update: {json.dumps(body)[:200]}')
    return jsonify({'status': 'ok'}), 200


# ── Health check ──────────────────────────────────────────────────────────────

@app.get('/health')
def health():
    return jsonify({'status': 'ok', 'service': 'kaya-marketing-webhook'}), 200


# ── Run ───────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    logger.info('Starting KayaSparsha webhook server on port 5001')
    app.run(host='0.0.0.0', port=5001, debug=False)
