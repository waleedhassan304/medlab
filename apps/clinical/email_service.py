import os
from django.core.mail import EmailMessage, send_mail
from django.conf import settings
from apps.clinical.models import DiagnosticOrder
from apps.clinical.pdf_generator import DiagnosticReportPDFGenerator

class SMTPEmailService:
    """
    Dedicated SMTP Email Notification Engine for MedLab LIMS.
    Replaces SMS/WhatsApp with direct SMTP email delivery for:
    - Official Diagnostic PDF Reports with cryptographic attachments
    - Critical Value Life-Threatening Alerts to Attending Physicians
    - Patient Order Confirmations & Phlebotomy Collection Receipts
    """

    @classmethod
    def send_order_confirmation_email(cls, order: DiagnosticOrder) -> bool:
        """
        Sends order intake confirmation and receipt to patient's email.
        """
        patient = order.patient
        recipient_email = patient.email
        if not recipient_email:
            print(f"==> [SMTP] No email registered for patient {patient.full_name} (MRN: {patient.mr_number}). Skipped.")
            return False

        subject = f"MedLab Diagnostics: Order Confirmation #{order.order_number}"
        body = f"""Assalam-o-Alaikum {patient.full_name},

Thank you for choosing MedLab Clinical Diagnostics.
Your diagnostic test requisition has been registered successfully.

Order Number: {order.order_number}
Patient MRN: {patient.mr_number}
Registered Branch: {order.branch.name}
Total Billed: PKR {order.net_payable}

Status: {order.status}
Expected Reporting Time: Today within standard turnaround time.

You can verify and download your verified report at any time by visiting:
https://verify.medlab.pk/report/{order.order_number}

Warm regards,
MedLab Clinical Diagnostics
UAN: 042-111-MEDLAB (633522)
"""
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient_email],
                fail_silently=False
            )
            print(f"==> [SMTP SUCCESS] Order confirmation email sent to {recipient_email}")
            return True
        except Exception as e:
            print(f"==> [SMTP ERROR] Failed to send order confirmation email: {e}")
            return False

    @classmethod
    def send_verified_report_email(cls, order: DiagnosticOrder) -> bool:
        """
        Attaches verified diagnostic report PDF and sends to both patient and referring doctor.
        """
        # Ensure report PDF exists
        relative_pdf_path = DiagnosticReportPDFGenerator.generate(order)
        full_pdf_path = os.path.join(settings.MEDIA_ROOT, relative_pdf_path)

        recipients = []
        if order.patient.email:
            recipients.append(order.patient.email)
        if order.referring_doctor and order.referring_doctor.email:
            recipients.append(order.referring_doctor.email)

        if not recipients:
            print(f"==> [SMTP] No recipient email found for Order #{order.order_number}. Skipped.")
            return False

        subject = f"Verified Diagnostic Report - MedLab LIMS [Order #{order.order_number}]"
        body = f"""Dear Recipient,

The clinical diagnostic report for {order.patient.full_name} (MRN: {order.patient.mr_number}) has been verified and released by Dr. Shireen Akram (Consultant Pathologist).

Order Number: {order.order_number}
Date of Collection: {order.created_at.strftime('%d-%b-%Y %I:%M %p')}
Issuing Branch: {order.branch.name}

The official, digitally signed PDF report is attached to this email.

You can also authenticate this document's tamper-proof cryptographic status at:
https://verify.medlab.pk/report/{order.order_number}

Sincerely,
Laboratory Information Services
MedLab Diagnostics
"""
        try:
            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=recipients
            )
            if os.path.exists(full_pdf_path):
                email.attach_file(full_pdf_path)
            
            email.send(fail_silently=False)
            print(f"==> [SMTP SUCCESS] Diagnostic PDF report dispatched to {', '.join(recipients)}")
            return True
        except Exception as e:
            print(f"==> [SMTP ERROR] Failed to dispatch report PDF email: {e}")
            return False

    @classmethod
    def send_critical_value_alert_email(cls, order: DiagnosticOrder, analyte_name: str, value: str, normal_range: str) -> bool:
        """
        High-priority urgent email alert to the referring physician for critical life-threatening values.
        """
        doctor = order.referring_doctor
        if not doctor or not doctor.email:
            print("==> [SMTP CRITICAL] No doctor email on file for critical alert.")
            return False

        subject = f"URGENT CLINICAL ALERT: Critical Value for Patient {order.patient.full_name} [MRN #{order.patient.mr_number}]"
        body = f"""ATTENTION: Dr. {doctor.get_full_name() or doctor.username},

This is an urgent high-priority notification from MedLab Clinical Diagnostics.
A critical life-threatening laboratory value has been observed for your referred patient:

Patient Name: {order.patient.full_name}
MR Number: {order.patient.mr_number}
Age / Sex: {order.patient.age_years} Yrs / {order.patient.gender}
Order Number: {order.order_number}

CRITICAL PARAMETER: {analyte_name}
OBSERVED VALUE: {value}
BIOLOGICAL NORMAL RANGE: {normal_range}

In accordance with ISO 15189 and Punjab Healthcare Commission (PHC) MSDS protocols, please confirm receipt and initiate immediate clinical intervention.

Pathologist On-Duty: Dr. Shireen Akram (PMDC # 12890-P)
Direct Lab Line: 042-111-633522
"""
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[doctor.email],
                fail_silently=False
            )
            print(f"==> [SMTP SUCCESS] Urgent critical value email alert sent to Dr. {doctor.email}")
            return True
        except Exception as e:
            print(f"==> [SMTP ERROR] Failed to send critical value alert email: {e}")
            return False

