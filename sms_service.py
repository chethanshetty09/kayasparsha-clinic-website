"""
SMS and WhatsApp Service using Twilio
For sending prescriptions and invoices to patients
"""

from twilio.rest import Client
import os
from datetime import datetime


class TwilioSMSService:
    """Service to send SMS and WhatsApp messages via Twilio"""

    def __init__(self):
        self.account_sid = os.environ.get('TWILIO_ACCOUNT_SID', '')
        self.auth_token = os.environ.get('TWILIO_AUTH_TOKEN', '')
        self.twilio_phone = os.environ.get('TWILIO_PHONE', '')

        if self.account_sid and self.auth_token:
            self.client = Client(self.account_sid, self.auth_token)
        else:
            self.client = None
            print("Warning: Twilio credentials not configured")

    def send_sms(self, to_phone, message):
        """
        Send SMS message
        :param to_phone: Recipient phone number (with country code)
        :param message: Message content
        :return: Message SID or error
        """
        if not self.client:
            return {
                'status': 'error',
                'message': 'Twilio not configured. Add TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_PHONE'
            }

        try:
            message_obj = self.client.messages.create(
                from_=self.twilio_phone,
                to=to_phone,
                body=message
            )
            return {
                'status': 'success',
                'message_id': message_obj.sid,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def send_whatsapp(self, to_phone, message):
        """
        Send WhatsApp message
        :param to_phone: Recipient WhatsApp number (with country code)
        :param message: Message content
        :return: Message SID or error
        """
        if not self.client:
            return {
                'status': 'error',
                'message': 'Twilio not configured'
            }

        try:
            message_obj = self.client.messages.create(
                from_=f'whatsapp:{self.twilio_phone}',
                to=f'whatsapp:{to_phone}',
                body=message
            )
            return {
                'status': 'success',
                'message_id': message_obj.sid,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def send_prescription_via_sms(self, patient_phone, prescription_id, doctor_name):
        """Send prescription notification via SMS"""
        message = f"""Namaste! Your prescription is ready at Kayasprasha Clinic.
Prescription ID: {prescription_id}
Doctor: {doctor_name}
Please visit us to collect your prescription or contact us for details.
📞 +91-XXXXXXXXXX
🌿 Kayasprasha Clinic"""

        return self.send_sms(patient_phone, message)

    def send_prescription_via_whatsapp(self, patient_phone, prescription_id, doctor_name, clinic_name='Kayasprasha'):
        """Send prescription notification via WhatsApp"""
        message = f"""🙏 Namaste! 🙏

Your prescription is ready at {clinic_name} Clinic.

📋 Prescription ID: {prescription_id}
👨‍⚕️ Doctor: {doctor_name}

Please visit us to collect your prescription or contact us for details.

📞 +91-XXXXXXXXXX
📧 Email: clinic@kayasprasha.com
🌿 {clinic_name} Clinic"""

        return self.send_whatsapp(patient_phone, message)

    def send_invoice_via_sms(self, patient_phone, invoice_id, total_amount):
        """Send invoice notification via SMS"""
        message = f"""Namaste! Your invoice is ready at Kayasprasha Clinic.
Invoice ID: {invoice_id}
Total Amount: ₹{total_amount:.2f}
Please visit us for payment or contact us.
📞 +91-XXXXXXXXXX
🌿 Kayasprasha Clinic"""

        return self.send_sms(patient_phone, message)

    def send_invoice_via_whatsapp(self, patient_phone, invoice_id, total_amount, clinic_name='Kayasprasha'):
        """Send invoice notification via WhatsApp"""
        message = f"""🙏 Namaste! 🙏

Your invoice is ready at {clinic_name} Clinic.

📄 Invoice ID: {invoice_id}
💰 Total Amount: ₹{total_amount:.2f}

Please visit us for payment or contact us for details.

📞 +91-XXXXXXXXXX
📧 Email: clinic@kayasprasha.com
🌿 {clinic_name} Clinic"""

        return self.send_whatsapp(patient_phone, message)

    def send_appointment_reminder(self, patient_phone, appointment_date, doctor_name, clinic_name='Kayasprasha'):
        """Send appointment reminder via SMS"""
        message = f"""Hi! This is a reminder for your appointment at {clinic_name} Clinic.
📅 Date: {appointment_date}
👨‍⚕️ Doctor: {doctor_name}
Please arrive 10 minutes early.
📞 +91-XXXXXXXXXX
🌿 {clinic_name} Clinic"""

        return self.send_sms(patient_phone, message)

    def send_followup_reminder(self, patient_phone, followup_date, clinic_name='Kayasprasha'):
        """Send follow-up reminder via WhatsApp"""
        message = f"""🙏 Namaste! 🙏

This is a friendly reminder for your follow-up visit at {clinic_name} Clinic.

📅 Follow-up Date: {followup_date}

Please confirm your appointment by replying to this message.

📞 +91-XXXXXXXXXX
🌿 {clinic_name} Clinic"""

        return self.send_whatsapp(patient_phone, message)


class SMSFallbackService:
    """Fallback service when Twilio is not configured"""

    @staticmethod
    def generate_shareable_link(content_type, content_id):
        """Generate a shareable link for manual sharing"""
        return f"https://kayasprasha.clinic/share/{content_type}/{content_id}"

    @staticmethod
    def generate_qr_code(data):
        """Generate QR code for WhatsApp/SMS sharing"""
        import qrcode
        qr = qrcode.QRCode()
        qr.add_data(data)
        qr.make()
        img = qr.make_image()
        return img
