"""
Additional API Routes for Kayasprasha Clinic
These routes should be added to the main app.py file

This file includes:
1. Report Generation Endpoints
2. PDF Download Endpoints
3. SMS/WhatsApp Sharing Endpoints
4. Additional Medical Records Endpoints
5. Dashboard Statistics Endpoints
"""

# ====================== REPORT GENERATION ENDPOINTS ======================

@app.route('/api/reports/export', methods=['GET'])
@token_required
@role_required(['admin'])
def export_report():
    """Export data as Excel report"""
    report_type = request.args.get('type', 'patients')

    try:
        from excel_service import ExcelReportGenerator
        from datetime import datetime

        generator = ExcelReportGenerator()

        if report_type == 'patients':
            patients = Patient.query.all()
            patients_data = [p.to_dict() for p in patients]
            filepath = generator.generate_patient_report(patients_data)

        elif report_type == 'medical_records':
            records = MedicalRecord.query.all()
            records_data = []
            for record in records:
                data = record.to_dict()
                data['doctor_name'] = User.query.get(record.doctor_id).name
                data['patient_id'] = Patient.query.get(record.patient_id).patient_id
                records_data.append(data)
            filepath = generator.generate_medical_records_report(records_data)

        elif report_type == 'invoices':
            invoices = Invoice.query.all()
            invoices_data = []
            for invoice in invoices:
                data = invoice.to_dict()
                patient = Patient.query.get(invoice.patient_id)
                data['patient_name'] = patient.name
                data['patient_id'] = patient.patient_id
                invoices_data.append(data)
            filepath = generator.generate_financial_report(invoices_data)

        elif report_type == 'prescriptions':
            prescriptions = Prescription.query.all()
            prescriptions_data = []
            for prescription in prescriptions:
                data = prescription.to_dict()
                doctor = User.query.get(prescription.doctor_id)
                patient = Patient.query.get(prescription.patient_id)
                data['doctor_name'] = doctor.name
                data['patient_id'] = patient.patient_id
                prescriptions_data.append(data)
            filepath = generator.generate_prescription_report(prescriptions_data)

        else:
            return jsonify({'message': 'Invalid report type'}), 400

        # Send file
        return send_file(filepath, as_attachment=True)

    except Exception as e:
        return jsonify({'message': f'Error generating report: {str(e)}'}), 500


# ====================== PDF DOWNLOAD ENDPOINTS ======================

@app.route('/api/prescriptions/<prescription_id>/pdf', methods=['GET'])
@token_required
def download_prescription_pdf(prescription_id):
    """Download prescription as PDF"""
    try:
        from pdf_service import PrescriptionPDF

        prescription = Prescription.query.filter_by(prescription_id=prescription_id).first()

        if not prescription:
            return jsonify({'message': 'Prescription not found'}), 404

        patient = Patient.query.get(prescription.patient_id)
        doctor = User.query.get(prescription.doctor_id)

        prescription_data = prescription.to_dict()
        patient_data = patient.to_dict()
        doctor_data = doctor.to_dict()

        pdf_generator = PrescriptionPDF()
        filepath = pdf_generator.generate_prescription_pdf(
            prescription_data,
            patient_data,
            doctor_data
        )

        # Mark as generated
        prescription.pdf_generated = True
        db.session.commit()

        return send_file(filepath, as_attachment=True, mimetype='application/pdf')

    except Exception as e:
        return jsonify({'message': f'Error generating PDF: {str(e)}'}), 500


@app.route('/api/invoices/<invoice_id>/pdf', methods=['GET'])
@token_required
def download_invoice_pdf(invoice_id):
    """Download invoice as PDF"""
    try:
        from pdf_service import PrescriptionPDF

        invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()

        if not invoice:
            return jsonify({'message': 'Invoice not found'}), 404

        patient = Patient.query.get(invoice.patient_id)

        invoice_data = invoice.to_dict()
        patient_data = patient.to_dict()
        clinic_data = {
            'name': 'Kayasprasha Clinic',
            'address': 'Your Address Here',
            'phone': 'Your Phone Here'
        }

        pdf_generator = PrescriptionPDF()
        filepath = pdf_generator.generate_invoice_pdf(
            invoice_data,
            patient_data,
            clinic_data
        )

        # Mark as printed
        invoice.is_printed = True
        db.session.commit()

        return send_file(filepath, as_attachment=True, mimetype='application/pdf')

    except Exception as e:
        return jsonify({'message': f'Error generating PDF: {str(e)}'}), 500


# ====================== SMS/WHATSAPP SHARING ENDPOINTS ======================

@app.route('/api/prescriptions/<prescription_id>/share-sms', methods=['POST'])
@token_required
def share_prescription_sms(prescription_id):
    """Share prescription via SMS"""
    try:
        from sms_service import TwilioSMSService

        prescription = Prescription.query.filter_by(prescription_id=prescription_id).first()

        if not prescription:
            return jsonify({'message': 'Prescription not found'}), 404

        patient = Patient.query.get(prescription.patient_id)
        doctor = User.query.get(prescription.doctor_id)

        if not patient.phone:
            return jsonify({'message': 'Patient phone number not available'}), 400

        sms_service = TwilioSMSService()
        result = sms_service.send_prescription_via_sms(
            patient.phone,
            prescription_id,
            doctor.name
        )

        return jsonify(result), 200 if result['status'] == 'success' else 500

    except Exception as e:
        return jsonify({'message': f'Error sending SMS: {str(e)}'}), 500


@app.route('/api/prescriptions/<prescription_id>/share-whatsapp', methods=['POST'])
@token_required
def share_prescription_whatsapp(prescription_id):
    """Share prescription via WhatsApp"""
    try:
        from sms_service import TwilioSMSService

        prescription = Prescription.query.filter_by(prescription_id=prescription_id).first()

        if not prescription:
            return jsonify({'message': 'Prescription not found'}), 404

        patient = Patient.query.get(prescription.patient_id)
        doctor = User.query.get(prescription.doctor_id)

        if not patient.phone:
            return jsonify({'message': 'Patient phone number not available'}), 400

        sms_service = TwilioSMSService()
        result = sms_service.send_prescription_via_whatsapp(
            patient.phone,
            prescription_id,
            doctor.name
        )

        return jsonify(result), 200 if result['status'] == 'success' else 500

    except Exception as e:
        return jsonify({'message': f'Error sending WhatsApp: {str(e)}'}), 500


@app.route('/api/invoices/<invoice_id>/share-sms', methods=['POST'])
@token_required
def share_invoice_sms(invoice_id):
    """Share invoice via SMS"""
    try:
        from sms_service import TwilioSMSService

        invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()

        if not invoice:
            return jsonify({'message': 'Invoice not found'}), 404

        patient = Patient.query.get(invoice.patient_id)

        if not patient.phone:
            return jsonify({'message': 'Patient phone number not available'}), 400

        sms_service = TwilioSMSService()
        result = sms_service.send_invoice_via_sms(
            patient.phone,
            invoice_id,
            invoice.total_amount
        )

        # Mark as SMS sent
        invoice.is_sms_sent = True
        db.session.commit()

        return jsonify(result), 200 if result['status'] == 'success' else 500

    except Exception as e:
        return jsonify({'message': f'Error sending SMS: {str(e)}'}), 500


@app.route('/api/invoices/<invoice_id>/share-whatsapp', methods=['POST'])
@token_required
def share_invoice_whatsapp(invoice_id):
    """Share invoice via WhatsApp"""
    try:
        from sms_service import TwilioSMSService

        invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()

        if not invoice:
            return jsonify({'message': 'Invoice not found'}), 404

        patient = Patient.query.get(invoice.patient_id)

        if not patient.phone:
            return jsonify({'message': 'Patient phone number not available'}), 400

        sms_service = TwilioSMSService()
        result = sms_service.send_invoice_via_whatsapp(
            patient.phone,
            invoice_id,
            invoice.total_amount
        )

        # Mark as SMS sent
        invoice.is_sms_sent = True
        db.session.commit()

        return jsonify(result), 200 if result['status'] == 'success' else 500

    except Exception as e:
        return jsonify({'message': f'Error sending WhatsApp: {str(e)}'}), 500


# ====================== DASHBOARD STATISTICS ENDPOINTS ======================

@app.route('/api/dashboard/stats', methods=['GET'])
@token_required
def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        today = datetime.utcnow().date()

        stats = {
            'total_patients': Patient.query.count(),
            'today_consultations': MedicalRecord.query.filter(
                MedicalRecord.visit_date >= datetime.combine(today, datetime.min.time())
            ).count(),
            'pending_invoices': Invoice.query.filter_by(payment_status='pending').count(),
            'total_revenue': 0,
            'paid_revenue': 0,
            'pending_revenue': 0
        }

        # Calculate revenue
        invoices = Invoice.query.all()
        for invoice in invoices:
            stats['total_revenue'] += invoice.total_amount
            if invoice.payment_status == 'paid':
                stats['paid_revenue'] += invoice.total_amount
            else:
                stats['pending_revenue'] += invoice.total_amount

        # Restrict data based on role
        if request.user_role == 'receptionist':
            stats.pop('total_revenue', None)
            stats.pop('paid_revenue', None)
            stats.pop('pending_revenue', None)

        return jsonify(stats), 200

    except Exception as e:
        return jsonify({'message': f'Error fetching stats: {str(e)}'}), 500


@app.route('/api/dashboard/today-appointments', methods=['GET'])
@token_required
@role_required(['doctor', 'admin'])
def get_today_appointments():
    """Get today's appointments"""
    try:
        today = datetime.utcnow().date()

        appointments = MedicalRecord.query.filter(
            MedicalRecord.visit_date >= datetime.combine(today, datetime.min.time())
        ).all()

        appointments_data = []
        for appointment in appointments:
            patient = Patient.query.get(appointment.patient_id)
            appointments_data.append({
                'patient_id': patient.patient_id,
                'patient_name': patient.name,
                'time': appointment.visit_date.strftime('%H:%M'),
                'chief_complaint': appointment.chief_complaint
            })

        return jsonify({
            'appointments': appointments_data,
            'count': len(appointments_data)
        }), 200

    except Exception as e:
        return jsonify({'message': f'Error fetching appointments: {str(e)}'}), 500


@app.route('/api/dashboard/revenue-summary', methods=['GET'])
@token_required
@role_required(['admin'])
def get_revenue_summary():
    """Get revenue summary"""
    try:
        invoices = Invoice.query.all()

        summary = {
            'total_invoices': len(invoices),
            'total_revenue': sum(inv.total_amount for inv in invoices),
            'paid_revenue': sum(inv.total_amount for inv in invoices if inv.payment_status == 'paid'),
            'pending_revenue': sum(inv.total_amount for inv in invoices if inv.payment_status == 'pending'),
            'average_invoice_value': sum(inv.total_amount for inv in invoices) / len(invoices) if invoices else 0
        }

        return jsonify(summary), 200

    except Exception as e:
        return jsonify({'message': f'Error fetching revenue: {str(e)}'}), 500


# ====================== PATIENT HISTORY ENDPOINTS ======================

@app.route('/api/patients/<int:patient_id>/complete-history', methods=['GET'])
@token_required
@role_required(['doctor', 'admin'])
def get_patient_complete_history(patient_id):
    """Get complete patient history"""
    try:
        patient = Patient.query.get(patient_id)

        if not patient:
            return jsonify({'message': 'Patient not found'}), 404

        medical_records = MedicalRecord.query.filter_by(patient_id=patient_id).all()
        prescriptions = Prescription.query.filter_by(patient_id=patient_id).all()
        invoices = Invoice.query.filter_by(patient_id=patient_id).all()

        return jsonify({
            'patient': patient.to_dict(),
            'medical_records': [record.to_dict() for record in medical_records],
            'prescriptions': [prescription.to_dict() for prescription in prescriptions],
            'invoices': [invoice.to_dict() for invoice in invoices],
            'total_visits': len(medical_records),
            'total_invoices': len(invoices)
        }), 200

    except Exception as e:
        return jsonify({'message': f'Error fetching history: {str(e)}'}), 500


# ====================== SEARCH ENDPOINTS ======================

@app.route('/api/search/patients', methods=['GET'])
@token_required
def search_patients():
    """Search patients by name or ID"""
    try:
        query = request.args.get('q', '').strip()

        if not query:
            return jsonify({'message': 'Search query required'}), 400

        patients = Patient.query.filter(
            (Patient.patient_id.ilike(f'%{query}%')) |
            (Patient.name.ilike(f'%{query}%')) |
            (Patient.phone.ilike(f'%{query}%'))
        ).limit(10).all()

        return jsonify({
            'results': [patient.to_dict() for patient in patients],
            'count': len(patients)
        }), 200

    except Exception as e:
        return jsonify({'message': f'Error searching: {str(e)}'}), 500


# ====================== INVOICE PAYMENT UPDATE ======================

@app.route('/api/invoices/<invoice_id>/payment', methods=['PUT'])
@token_required
@role_required(['admin', 'receptionist'])
def update_invoice_payment(invoice_id):
    """Update invoice payment status"""
    try:
        data = request.get_json()

        invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()

        if not invoice:
            return jsonify({'message': 'Invoice not found'}), 404

        invoice.payment_status = data.get('payment_status', invoice.payment_status)
        invoice.payment_method = data.get('payment_method', invoice.payment_method)

        db.session.commit()

        return jsonify({
            'message': 'Invoice updated successfully',
            'invoice': invoice.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'message': f'Error updating invoice: {str(e)}'}), 500


# ====================== NOTE TO DEVELOPER ======================
"""
How to integrate these routes into app.py:

1. Copy all the functions from this file
2. Paste them into app.py after the existing routes
3. Make sure to import the required modules at the top:
   - from flask import send_file
   - from pdf_service import PrescriptionPDF
   - from sms_service import TwilioSMSService
   - from excel_service import ExcelReportGenerator

4. These routes require JWT authentication and role-based access control
   - Use @token_required decorator for authentication
   - Use @role_required(['admin']) decorator for authorization

5. Update the Twilio phone number format in sms_service.py for Indian numbers
   - Indian format: +91XXXXXXXXXX (without country code: 91XXXXXXXXXX)

6. Test all endpoints after integration
"""
