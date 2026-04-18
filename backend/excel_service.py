"""
Excel Report Generation Service
For exporting patient data, medical records, and financial reports
"""

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
import os


class ExcelReportGenerator:
    """Generate Excel reports for Kayasprasha Clinic"""

    def __init__(self, output_path='reports'):
        self.output_path = output_path
        os.makedirs(output_path, exist_ok=True)
        self.clinic_name = 'KAYASPRASHA CLINIC'

    def _add_header_style(self, ws, start_row=1, header_color='2C5F2D'):
        """Apply header styling"""
        header_fill = PatternFill(start_color=header_color, end_color=header_color, fill_type='solid')
        header_font = Font(bold=True, color='FFFFFF', size=12)

        for cell in ws[start_row]:
            if cell.value:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center', vertical='center')

    def _add_borders(self, ws, start_row, end_row, start_col, end_col):
        """Add borders to cells"""
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for row in ws.iter_rows(min_row=start_row, max_row=end_row,
                                min_col=start_col, max_col=end_col):
            for cell in row:
                cell.border = thin_border

    def _set_column_widths(self, ws, column_widths):
        """Set column widths"""
        for idx, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(idx)].width = width

    def generate_patient_report(self, patients_data):
        """
        Generate patient report
        patients_data: List of patient dictionaries
        """
        filename = f"patient_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(self.output_path, filename)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Patients'

        # Title
        ws['A1'] = self.clinic_name
        ws['A1'].font = Font(bold=True, size=14, color='2C5F2D')
        ws.merge_cells('A1:H1')

        ws['A2'] = f"Patient Report - Generated on {datetime.now().strftime('%d-%m-%Y %H:%M')}"
        ws['A2'].font = Font(size=10, italic=True)
        ws.merge_cells('A2:H2')

        # Headers
        headers = ['Patient ID', 'Name', 'Age', 'Sex', 'Phone', 'City', 'Blood Group', 'Registration Date']
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_num)
            cell.value = header

        self._add_header_style(ws, start_row=4)

        # Data
        for row_num, patient in enumerate(patients_data, 5):
            ws.cell(row=row_num, column=1).value = patient.get('patient_id', 'N/A')
            ws.cell(row=row_num, column=2).value = patient.get('name', 'N/A')
            ws.cell(row=row_num, column=3).value = patient.get('age', 'N/A')
            ws.cell(row=row_num, column=4).value = patient.get('sex', 'N/A')
            ws.cell(row=row_num, column=5).value = patient.get('phone', 'N/A')
            ws.cell(row=row_num, column=6).value = patient.get('city', 'N/A')
            ws.cell(row=row_num, column=7).value = patient.get('blood_group', 'N/A')
            ws.cell(row=row_num, column=8).value = patient.get('registration_date', 'N/A')

        # Set column widths
        self._set_column_widths(ws, [15, 20, 8, 8, 15, 15, 12, 18])

        # Add borders
        if len(patients_data) > 0:
            self._add_borders(ws, 4, 4 + len(patients_data), 1, 8)

        wb.save(filepath)
        return filepath

    def generate_medical_records_report(self, records_data):
        """
        Generate medical records report
        records_data: List of medical record dictionaries
        """
        filename = f"medical_records_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(self.output_path, filename)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Medical Records'

        # Title
        ws['A1'] = self.clinic_name
        ws['A1'].font = Font(bold=True, size=14, color='2C5F2D')
        ws.merge_cells('A1:J1')

        ws['A2'] = f"Medical Records Report - Generated on {datetime.now().strftime('%d-%m-%Y %H:%M')}"
        ws['A2'].font = Font(size=10, italic=True)
        ws.merge_cells('A2:J2')

        # Headers
        headers = ['Visit Date', 'Patient ID', 'Chief Complaint', 'Diagnosis', 'Doctor Name', 'Previous History', 'Family History', 'Follow-up', 'Created At', 'Notes']
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_num)
            cell.value = header

        self._add_header_style(ws, start_row=4)

        # Data
        for row_num, record in enumerate(records_data, 5):
            ws.cell(row=row_num, column=1).value = record.get('visit_date', 'N/A')
            ws.cell(row=row_num, column=2).value = record.get('patient_id', 'N/A')
            ws.cell(row=row_num, column=3).value = record.get('chief_complaint', 'N/A')
            ws.cell(row=row_num, column=4).value = record.get('diagnosis', 'N/A')
            ws.cell(row=row_num, column=5).value = record.get('doctor_name', 'N/A')
            ws.cell(row=row_num, column=6).value = record.get('previous_medical_history', 'N/A')
            ws.cell(row=row_num, column=7).value = record.get('family_history', 'N/A')
            ws.cell(row=row_num, column=8).value = record.get('follow_up_date', 'N/A')
            ws.cell(row=row_num, column=9).value = record.get('created_at', 'N/A')
            ws.cell(row=row_num, column=10).value = record.get('treatment_notes', 'N/A')

        # Set column widths
        self._set_column_widths(ws, [15, 12, 15, 15, 15, 15, 15, 12, 15, 20])

        # Add borders
        if len(records_data) > 0:
            self._add_borders(ws, 4, 4 + len(records_data), 1, 10)

        # Enable text wrapping for notes column
        for row in ws.iter_rows(min_col=10, max_col=10, min_row=5, max_row=4 + len(records_data)):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical='top')

        wb.save(filepath)
        return filepath

    def generate_financial_report(self, invoices_data):
        """
        Generate financial/invoice report
        invoices_data: List of invoice dictionaries
        """
        filename = f"financial_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(self.output_path, filename)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Invoices'

        # Title
        ws['A1'] = self.clinic_name
        ws['A1'].font = Font(bold=True, size=14, color='2C5F2D')
        ws.merge_cells('A1:H1')

        ws['A2'] = f"Financial Report - Generated on {datetime.now().strftime('%d-%m-%Y %H:%M')}"
        ws['A2'].font = Font(size=10, italic=True)
        ws.merge_cells('A2:H2')

        # Headers
        headers = ['Invoice ID', 'Patient ID', 'Patient Name', 'Subtotal', 'Tax', 'Total Amount', 'Payment Status', 'Date']
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_num)
            cell.value = header

        self._add_header_style(ws, start_row=4)

        # Data
        total_revenue = 0
        paid_amount = 0

        for row_num, invoice in enumerate(invoices_data, 5):
            ws.cell(row=row_num, column=1).value = invoice.get('invoice_id', 'N/A')
            ws.cell(row=row_num, column=2).value = invoice.get('patient_id', 'N/A')
            ws.cell(row=row_num, column=3).value = invoice.get('patient_name', 'N/A')
            ws.cell(row=row_num, column=4).value = invoice.get('subtotal', 0)
            ws.cell(row=row_num, column=5).value = invoice.get('tax_amount', 0)
            ws.cell(row=row_num, column=6).value = invoice.get('total_amount', 0)
            ws.cell(row=row_num, column=7).value = invoice.get('payment_status', 'Pending')
            ws.cell(row=row_num, column=8).value = invoice.get('issued_date', 'N/A')

            total_revenue += invoice.get('total_amount', 0)
            if invoice.get('payment_status') == 'paid':
                paid_amount += invoice.get('total_amount', 0)

        # Summary section
        summary_row = 5 + len(invoices_data) + 2

        ws.cell(row=summary_row, column=1).value = "SUMMARY"
        ws.cell(row=summary_row, column=1).font = Font(bold=True, size=11, color='2C5F2D')

        ws.cell(row=summary_row + 1, column=1).value = "Total Invoices:"
        ws.cell(row=summary_row + 1, column=2).value = len(invoices_data)

        ws.cell(row=summary_row + 2, column=1).value = "Total Revenue:"
        ws.cell(row=summary_row + 2, column=2).value = total_revenue
        ws.cell(row=summary_row + 2, column=2).number_format = '₹#,##0.00'

        ws.cell(row=summary_row + 3, column=1).value = "Amount Paid:"
        ws.cell(row=summary_row + 3, column=2).value = paid_amount
        ws.cell(row=summary_row + 3, column=2).number_format = '₹#,##0.00'

        ws.cell(row=summary_row + 4, column=1).value = "Amount Pending:"
        ws.cell(row=summary_row + 4, column=2).value = total_revenue - paid_amount
        ws.cell(row=summary_row + 4, column=2).number_format = '₹#,##0.00'

        # Set column widths
        self._set_column_widths(ws, [15, 12, 18, 12, 10, 12, 15, 15])

        # Format currency columns
        for row in ws.iter_rows(min_col=4, max_col=6, min_row=5, max_row=4 + len(invoices_data)):
            for cell in row:
                cell.number_format = '₹#,##0.00'

        # Add borders
        if len(invoices_data) > 0:
            self._add_borders(ws, 4, 4 + len(invoices_data), 1, 8)

        wb.save(filepath)
        return filepath

    def generate_prescription_report(self, prescriptions_data):
        """
        Generate prescriptions report
        prescriptions_data: List of prescription dictionaries
        """
        filename = f"prescriptions_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(self.output_path, filename)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Prescriptions'

        # Title
        ws['A1'] = self.clinic_name
        ws['A1'].font = Font(bold=True, size=14, color='2C5F2D')
        ws.merge_cells('A1:G1')

        ws['A2'] = f"Prescription Report - Generated on {datetime.now().strftime('%d-%m-%Y %H:%M')}"
        ws['A2'].font = Font(size=10, italic=True)
        ws.merge_cells('A2:G2')

        # Headers
        headers = ['Prescription ID', 'Patient ID', 'Doctor', 'Date', 'Duration (Days)', 'Status', 'Notes']
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_num)
            cell.value = header

        self._add_header_style(ws, start_row=4)

        # Data
        for row_num, prescription in enumerate(prescriptions_data, 5):
            ws.cell(row=row_num, column=1).value = prescription.get('prescription_id', 'N/A')
            ws.cell(row=row_num, column=2).value = prescription.get('patient_id', 'N/A')
            ws.cell(row=row_num, column=3).value = prescription.get('doctor_name', 'N/A')
            ws.cell(row=row_num, column=4).value = prescription.get('prescription_date', 'N/A')
            ws.cell(row=row_num, column=5).value = prescription.get('duration_days', 'N/A')
            ws.cell(row=row_num, column=6).value = 'Generated' if prescription.get('pdf_generated') else 'Pending'
            ws.cell(row=row_num, column=7).value = prescription.get('dietary_advice', 'N/A')

        # Set column widths
        self._set_column_widths(ws, [18, 12, 15, 15, 15, 12, 20])

        # Add borders
        if len(prescriptions_data) > 0:
            self._add_borders(ws, 4, 4 + len(prescriptions_data), 1, 7)

        wb.save(filepath)
        return filepath
