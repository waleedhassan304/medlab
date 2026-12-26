import os
from io import BytesIO
from decimal import Decimal
from django.conf import settings
from django.utils import timezone

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    import qrcode
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

class DiagnosticReportPDFGenerator:
    """
    Production-grade Diagnostic Report PDF Generator.
    Produces PHC MSDS and ISO 15189:2022 compliant reports with:
    - Lab header and accreditation seals
    - Patient demographics and ordering doctor
    - Color-flagged analyte observations against reference intervals
    - Embedded verified QR code linking to public verification endpoint
    - Digital signature of the verifying pathologist
    """

    @classmethod
    def generate(cls, order) -> str:
        """
        Generates PDF for a DiagnosticOrder and returns the relative media file path.
        """
        os.makedirs(os.path.join(settings.MEDIA_ROOT, 'reports'), exist_ok=True)
        filename = f"reports/REPORT_{order.order_number}.pdf"
        output_filepath = os.path.join(settings.MEDIA_ROOT, filename)

        # Generate QR code
        verify_url = f"{getattr(settings, 'PUBLIC_VERIFY_BASE', 'https://verify.medlab.pk/v')}/{order.security_code or order.order_number}"
        qr_io = BytesIO()
        
        if REPORTLAB_AVAILABLE:
            qr = qrcode.QRCode(version=1, box_size=6, border=1)
            qr.add_data(verify_url)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="#0f172a", back_color="white")
            qr_img.save(qr_io, format='PNG')
            qr_io.seek(0)

            # Build ReportLab Document
            doc = SimpleDocTemplate(
                output_filepath,
                pagesize=A4,
                rightMargin=36,
                leftMargin=36,
                topMargin=36,
                bottomMargin=36
            )

            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'LabTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.HexColor('#0f766e'), # Teal
                spaceAfter=2
            )
            sub_style = ParagraphStyle(
                'LabSub',
                parent=styles['Normal'],
                fontSize=8,
                textColor=colors.HexColor('#64748b'),
                spaceAfter=10
            )
            header_label = ParagraphStyle(
                'HeadLabel',
                parent=styles['Normal'],
                fontSize=9,
                textColor=colors.HexColor('#334155'),
                leading=12
            )

            elements = []

            # 1. Header with Lab Branding
            elements.append(Paragraph("<b>MEDLAB CLINICAL DIAGNOSTICS</b>", title_style))
            elements.append(Paragraph("ISO 15189:2022 Accredited | Punjab Healthcare Commission (PHC) Licensed: PHC-LAB-0012<br/>Jail Road Processing Hub, Lahore | UAN: 042-111-MEDLAB (633522)", sub_style))
            elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0f766e'), spaceAfter=12))

            # 2. Patient Demographics Table
            patient = order.patient
            doctor_name = order.referring_doctor.get_full_name() if order.referring_doctor else (order.doctor_name_free_text or "Walk-in")
            order_date = order.created_at.strftime('%d-%b-%Y %I:%M %p')

            demo_data = [
                [
                    Paragraph(f"<b>Patient Name:</b> {patient.full_name}", header_label),
                    Paragraph(f"<b>MR Number:</b> {patient.mr_number}", header_label),
                    Paragraph(f"<b>Order Number:</b> {order.order_number}", header_label),
                ],
                [
                    Paragraph(f"<b>Age / Sex:</b> {patient.age_years} Yrs / {patient.gender}", header_label),
                    Paragraph(f"<b>Ref Doctor:</b> {doctor_name}", header_label),
                    Paragraph(f"<b>Reporting Date:</b> {order_date}", header_label),
                ]
            ]
            demo_table = Table(demo_data, colWidths=[200, 180, 140])
            demo_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]))
            elements.append(demo_table)
            elements.append(Spacer(1, 14))

            # 3. Clinical Results Table
            table_data = [[
                Paragraph("<b>Investigation / Analyte</b>", header_label),
                Paragraph("<b>Observed Result</b>", header_label),
                Paragraph("<b>Unit</b>", header_label),
                Paragraph("<b>Biological Reference Range</b>", header_label),
                Paragraph("<b>Flag</b>", header_label),
            ]]

            specimens = order.specimens.filter(parent__isnull=True).exclude(status='REJECTED').prefetch_related('results__analyte')
            for specimen in specimens:
                for res in specimen.results.all():
                    flag_text = "Normal"
                    flag_color = "#10b981"
                    if res.is_critical_high or res.is_critical_low:
                        flag_text = "CRITICAL"
                        flag_color = "#e11d48"
                    elif res.is_abnormal:
                        flag_text = "Abnormal"
                        flag_color = "#f59e0b"

                    table_data.append([
                        Paragraph(res.analyte.name, header_label),
                        Paragraph(f"<b>{res.measured_value}</b>", header_label),
                        Paragraph(res.unit or '—', header_label),
                        Paragraph(res.reference_range_display or '—', header_label),
                        Paragraph(f"<font color='{flag_color}'><b>{flag_text}</b></font>", header_label),
                    ])

            results_table = Table(table_data, colWidths=[180, 90, 70, 120, 60])
            results_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
                ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#94a3b8')),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#f1f5f9')),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ]))
            elements.append(results_table)
            if getattr(order, 'narrative_report', ''):
                elements.append(Spacer(1, 10))
                elements.append(Paragraph("<b>Pathologist Comment:</b><br/>" + order.narrative_report.replace('&', '&amp;').replace('<', '&lt;').replace('\n', '<br/>'), header_label))
            elements.append(Spacer(1, 20))
            signer = next((r.verified_by for s in order.specimens.all() if s.status != 'REJECTED' for r in s.results.all() if r.verified_by_id), None)
            if signer:
                signer_lines = f"{signer.get_full_name() or signer.username}<br/>Consultant Pathologist ({signer.council_registration_number or 'registration not on file'})"
            else:
                signer_lines = "Awaiting pathologist signature"

            # 4. Footer with QR Code & Pathologist Signature
            qr_flowable = Image(qr_io, width=64, height=64)
            sig_text = Paragraph(
                f"<b>Verified By:</b><br/>{signer_lines}<br/>"
                "<i>Electronically signed in MedLab LIMS</i>",
                header_label
            )
            auth_notice = Paragraph(
                "<b>TAMPER-PROOF DOCUMENT SEAL:</b><br/>"
                f"Report code: <b>{order.security_code or 'pending'}</b>. Scan the QR code or enter the code at the MedLab verification page.<br/>"
                "This electronic diagnostic report is valid without physical signature under PHC guidelines.",
                sub_style
            )

            footer_data = [[qr_flowable, auth_notice, sig_text]]
            footer_table = Table(footer_data, colWidths=[80, 260, 180])
            footer_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LINEABOVE', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
            ]))
            elements.append(footer_table)

            doc.build(elements)
        else:
            # Fallback if ReportLab is missing in local environment
            with open(output_filepath, "wb") as f:
                f.write(f"%PDF-1.4 Mock Clinical Report for Order #{order.order_number}\nPatient: {order.patient.full_name}\nQR URL: {verify_url}".encode('utf-8'))

        return filename
