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
    """
    Asynchronous task calculating referral commission upon payment confirmation.
    Evaluates configured commission rules (Percentage vs Flat-fee) and posts to ledger.
    """
    try:
        order = DiagnosticOrder.objects.get(id=order_id)
        if not order.referring_doctor:
            return {"status": "SKIPPED", "reason": "No referring doctor attached"}

        invoice = getattr(order, 'invoice', None)
        if not invoice or not invoice.is_fully_paid:
            return {"status": "PENDING", "reason": "Invoice unpaid"}

        rule = DoctorCommissionRule.objects.filter(doctor=order.referring_doctor, is_active=True).first()
        if not rule:
            return {"status": "SKIPPED", "reason": "No active commission rule"}

        commission_earned = Decimal("0.00")
        billed_amount = invoice.net_amount

        # Check minimum invoice threshold
        if billed_amount < rule.minimum_invoice_threshold:
            commission_earned = Decimal("0.00")
        elif rule.rule_type == CommissionRuleType.PERCENTAGE:
            commission_earned = (billed_amount * rule.percentage_rate) / Decimal("100.00")
        elif rule.rule_type == CommissionRuleType.FLAT_FEE:
            profile_count = order.profiles.count() or 1
            commission_earned = rule.flat_fee_per_profile * Decimal(profile_count)

        entry, created = DoctorCommissionEntry.objects.update_or_create(
            doctor=order.referring_doctor,
            order=order,
            defaults={
                "invoice": invoice,
                "billed_amount": billed_amount,
                "commission_earned": round(commission_earned, 2),
                "is_settled": False
            }
        )

        return {
            "status": "SUCCESS",
            "doctor": order.referring_doctor.username,
            "order": order.order_number,
            "commission_earned": str(entry.commission_earned)
        }
    except Exception as e:
        print(f"==> Error computing doctor commission: {str(e)}")
        return {"status": "FAILED", "error": str(e)}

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
