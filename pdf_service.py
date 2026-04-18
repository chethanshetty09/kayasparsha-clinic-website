"""
PDF Generation Service for Prescriptions and Invoices
Using ReportLab for PDF creation
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from datetime import datetime
import os


class PrescriptionPDF:
    """Generate PDF prescriptions"""

    def __init__(self, output_path='pdfs'):
        self.output_path = output_path
        os.makedirs(output_path, exist_ok=True)

    def generate_prescription_pdf(self, prescription_data, patient_data, doctor_data):
        """
        Generate prescription PDF

        prescription_data: {
            'prescription_id': 'RX-...',
            'prescription_date': datetime,
            'oral_medications': [...],
            'panchakarma_therapies': [...],
            'duration_days': int,
            'dietary_advice': str,
            'lifestyle_advice': str,
            'precautions': str
        }
        patient_data: {'name', 'patient_id', 'age', 'sex', 'phone'}
        doctor_data: {'name', 'email', 'phone'}
        """

        filename = f"prescription_{prescription_data['prescription_id']}.pdf"
        filepath = os.path.join(self.output_path, filename)

        doc = SimpleDocTemplate(filepath, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()

        # Header
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2C5F2D'),
            spaceAfter=6,
            alignment=TA_CENTER
        )

        subtitle_style = ParagraphStyle(
            'Subtitle',
            parent=styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#666666'),
            alignment=TA_CENTER,
            spaceAfter=12
        )

        story.append(Paragraph("KAYASPRASHA", title_style))
        story.append(Paragraph("Ayurvedic Clinic & Wellness Center", subtitle_style))
        story.append(Spacer(1, 0.2*inch))

        # Prescription ID and Date
        header_data = [
            ['Prescription ID:', prescription_data['prescription_id'], 'Date:', datetime.now().strftime('%d-%m-%Y')],
            ['Doctor:', doctor_data['name'], 'Contact:', doctor_data['phone']]
        ]

        header_table = Table(header_data, colWidths=[1.5*inch, 2*inch, 1.5*inch, 1.5*inch])
        header_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))

        story.append(header_table)
        story.append(Spacer(1, 0.2*inch))

        # Patient Information
        patient_info_style = ParagraphStyle(
            'PatientInfo',
            parent=styles['Normal'],
            fontSize=10,
            fontName='Helvetica-Bold'
        )

        story.append(Paragraph("PATIENT INFORMATION", patient_info_style))

        patient_data_table = [
            ['Patient ID:', patient_data.get('patient_id', 'N/A'), 'Age:', str(patient_data.get('age', 'N/A')), 'Sex:', patient_data.get('sex', 'N/A')],
            ['Patient Name:', patient_data['name'], 'Phone:', patient_data.get('phone', 'N/A'), '', '']
        ]

        patient_table = Table(patient_data_table, colWidths=[1*inch, 2*inch, 0.8*inch, 1*inch, 0.6*inch, 1.1*inch])
        patient_table.setStyle(TableStyle([
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2C5F2D')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LINEBELOW', (0, -1), (-1, -1), 1, colors.HexColor('#CCCCCC'))
        ]))

        story.append(patient_table)
        story.append(Spacer(1, 0.2*inch))

        # Oral Medications
        if prescription_data.get('oral_medications'):
            story.append(Paragraph("ORAL MEDICATIONS", patient_info_style))

            med_data = [['S.No', 'Medicine Name', 'Form', 'Dosage', 'Frequency', 'Duration']]

            for idx, med in enumerate(prescription_data['oral_medications'], 1):
                med_data.append([
                    str(idx),
                    med.get('medication_name', ''),
                    med.get('form', ''),
                    med.get('dosage', ''),
                    med.get('frequency', ''),
                    med.get('duration', '')
                ])

            med_table = Table(med_data, colWidths=[0.4*inch, 1.8*inch, 0.9*inch, 1*inch, 1.2*inch, 1*inch])
            med_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8F5E9')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#2C5F2D')),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('ALIGN', (0, 1), (-1, -1), 'LEFT'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')])
            ]))

            story.append(med_table)
            story.append(Spacer(1, 0.15*inch))

        # Panchakarma Therapies
        if prescription_data.get('panchakarma_therapies'):
            story.append(Paragraph("PANCHAKARMA THERAPIES", patient_info_style))

            therapy_data = [['S.No', 'Therapy Type', 'Duration (Days)', 'Sessions/Week']]

            for idx, therapy in enumerate(prescription_data['panchakarma_therapies'], 1):
                therapy_data.append([
                    str(idx),
                    therapy.get('therapy_type', ''),
                    str(therapy.get('duration_days', '')),
                    str(therapy.get('sessions_per_week', ''))
                ])

            therapy_table = Table(therapy_data, colWidths=[0.4*inch, 2.5*inch, 1.5*inch, 1.5*inch])
            therapy_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8F5E9')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#2C5F2D')),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('ALIGN', (0, 1), (-1, -1), 'LEFT'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')])
            ]))

            story.append(therapy_table)
            story.append(Spacer(1, 0.15*inch))

        # Dietary and Lifestyle Advice
        if prescription_data.get('dietary_advice'):
            story.append(Paragraph("DIETARY ADVICE", patient_info_style))
            story.append(Paragraph(prescription_data['dietary_advice'], styles['Normal']))
            story.append(Spacer(1, 0.1*inch))

        if prescription_data.get('lifestyle_advice'):
            story.append(Paragraph("LIFESTYLE ADVICE", patient_info_style))
            story.append(Paragraph(prescription_data['lifestyle_advice'], styles['Normal']))
            story.append(Spacer(1, 0.1*inch))

        if prescription_data.get('precautions'):
            story.append(Paragraph("PRECAUTIONS", patient_info_style))
            story.append(Paragraph(prescription_data['precautions'], styles['Normal']))
            story.append(Spacer(1, 0.1*inch))

        # Doctor Signature Area
        story.append(Spacer(1, 0.3*inch))

        signature_data = [
            ['', '', ''],
            ['', '', 'Authorized by'],
            ['', '', doctor_data['name']],
            ['', '', '(Doctor, Kayasprasha Clinic)']
        ]

        signature_table = Table(signature_data, colWidths=[2*inch, 1.5*inch, 2.5*inch])
        signature_table.setStyle(TableStyle([
            ('ALIGN', (2, 0), (2, -1), 'CENTER'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('LINEABOVE', (2, 1), (2, 1), 2, colors.black)
        ]))

        story.append(signature_table)
        story.append(Spacer(1, 0.2*inch))

        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.grey,
            alignment=TA_CENTER
        )

        story.append(Paragraph("This is a digitally generated prescription from Kayasprasha Clinic Management System", footer_style))

        # Build PDF
        doc.build(story)

        return filepath

    def generate_invoice_pdf(self, invoice_data, patient_data, clinic_data):
        """Generate invoice PDF"""

        filename = f"invoice_{invoice_data['invoice_id']}.pdf"
        filepath = os.path.join(self.output_path, filename)

        doc = SimpleDocTemplate(filepath, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()

        # Header
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            textColor=colors.HexColor('#2C5F2D'),
            spaceAfter=3,
            alignment=TA_CENTER
        )

        story.append(Paragraph("KAYASPRASHA", title_style))
        story.append(Paragraph("Ayurvedic Clinic & Wellness Center", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))

        # Invoice Details
        invoice_header = [
            ['INVOICE', '', 'Invoice #:', invoice_data['invoice_id']],
            ['', '', 'Date:', invoice_data['issued_date'].strftime('%d-%m-%Y') if hasattr(invoice_data['issued_date'], 'strftime') else invoice_data['issued_date']]
        ]

        header_table = Table(invoice_header, colWidths=[2*inch, 2*inch, 1.5*inch, 1.5*inch])
        header_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (0, 0), 14),
            ('TEXTCOLOR', (0, 0), (0, 0), colors.HexColor('#2C5F2D')),
            ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
            ('FONTSIZE', (2, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))

        story.append(header_table)
        story.append(Spacer(1, 0.15*inch))

        # Bill To
        bill_to_data = [
            ['BILL TO', '', '', ''],
            [f"Patient: {patient_data['name']}", '', 'Phone:', patient_data.get('phone', 'N/A')],
            [f"Patient ID: {patient_data.get('patient_id', 'N/A')}", '', 'Email:', patient_data.get('email', 'N/A')]
        ]

        bill_table = Table(bill_to_data, colWidths=[2.5*inch, 1.5*inch, 1*inch, 1.5*inch])
        bill_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('TEXTCOLOR', (0, 0), (0, 0), colors.HexColor('#2C5F2D'))
        ]))

        story.append(bill_table)
        story.append(Spacer(1, 0.2*inch))

        # Items Table
        items_data = [['Description', 'Quantity', 'Unit Price', 'Total']]

        for item in invoice_data['items']:
            items_data.append([
                item['description'] or item.get('service_name', 'Service'),
                str(item['quantity']),
                f"₹{item['unit_price']:.2f}",
                f"₹{item['total_price']:.2f}"
            ])

        items_table = Table(items_data, colWidths=[3.5*inch, 0.8*inch, 1*inch, 1*inch])
        items_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8F5E9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#2C5F2D')),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')])
        ]))

        story.append(items_table)
        story.append(Spacer(1, 0.15*inch))

        # Totals
        totals_data = [
            ['', 'Subtotal:', f"₹{invoice_data['subtotal']:.2f}"],
            ['', 'Tax (5%):', f"₹{invoice_data['tax_amount']:.2f}"],
            ['', 'TOTAL:', f"₹{invoice_data['total_amount']:.2f}"]
        ]

        totals_table = Table(totals_data, colWidths=[3.5*inch, 1.5*inch, 1.5*inch])
        totals_table.setStyle(TableStyle([
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('FONTSIZE', (1, 0), (-1, -1), 10),
            ('FONTNAME', (1, 2), (-1, 2), 'Helvetica-Bold'),
            ('FONTSIZE', (1, 2), (-1, 2), 12),
            ('TEXTCOLOR', (1, 2), (-1, 2), colors.HexColor('#2C5F2D')),
            ('LINEABOVE', (1, 2), (-1, 2), 2, colors.black),
            ('TOPPADDING', (1, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (1, 0), (-1, -1), 5),
        ]))

        story.append(totals_table)
        story.append(Spacer(1, 0.2*inch))

        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.grey,
            alignment=TA_CENTER
        )

        story.append(Paragraph(f"Payment Status: {invoice_data['payment_status'].upper()}", footer_style))
        story.append(Paragraph("Thank you for choosing Kayasprasha Clinic!", footer_style))

        # Build PDF
        doc.build(story)

        return filepath
