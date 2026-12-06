import os
from decimal import Decimal
from celery import shared_task
from django.conf import settings
from django.utils import timezone
from apps.clinical.models import DiagnosticOrder, Result, OrderStatus
from apps.finance.models import Invoice, DoctorCommissionRule, DoctorCommissionEntry, CommissionRuleType
from apps.clinical.pdf_generator import DiagnosticReportPDFGenerator
from apps.clinical.email_service import SMTPEmailService

@shared_task
def generate_patient_report_pdf(order_id: int):
    """
    Asynchronous PDF Generation & SMTP Email Dispatch Task.
    Produces official diagnostic report PDF and dispatches it via SMTP email
    with the PDF attached to patient and referring physician.
    """
    try:
        order = DiagnosticOrder.objects.prefetch_related('specimens__results__analyte', 'patient', 'referring_doctor', 'branch').get(id=order_id)
        relative_path = DiagnosticReportPDFGenerator.generate(order)
        print(f"==> [PDF GENERATOR] Official Report PDF created for Order #{order.order_number} at {relative_path}")

        # Dispatch via SMTP Email
        email_sent = SMTPEmailService.send_verified_report_email(order)

        return {
            "status": "SUCCESS",
            "order_number": order.order_number,
            "path": relative_path,
            "email_dispatched": email_sent
        }
    except Exception as e:
        print(f"==> Error in generate_patient_report_pdf for order {order_id}: {str(e)}")
        return {"status": "FAILED", "error": str(e)}

@shared_task
def calculate_doctor_commission_task(order_id: int):
    """Kept for queued jobs. The rules live in apps/finance/commission.py."""
    from apps.finance.commission import accrue_commission
    order = DiagnosticOrder.objects.filter(id=order_id).first()
    entry = accrue_commission(order) if order else None
    return {"status": "SUCCESS" if entry else "SKIPPED", "order_id": order_id}


@shared_task
def send_email_order_confirmation_task(order_id: int):
    """
    Asynchronous task sending patient receipt & order confirmation via SMTP email.
    """
    try:
        order = DiagnosticOrder.objects.select_related('patient', 'branch').get(id=order_id)
        return SMTPEmailService.send_order_confirmation_email(order)
    except Exception as e:
        print(f"==> Error sending order confirmation email: {e}")
        return False

@shared_task
def send_critical_value_email_task(order_id: int, analyte_name: str, value: str, normal_range: str):
    """
    Asynchronous task sending urgent critical value notification to doctor via SMTP email.
    """
    try:
        order = DiagnosticOrder.objects.select_related('patient', 'referring_doctor').get(id=order_id)
        return SMTPEmailService.send_critical_value_alert_email(order, analyte_name, value, normal_range)
    except Exception as e:
        print(f"==> Error sending critical value email alert: {e}")
        return False
