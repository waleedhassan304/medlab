from django.contrib import admin
from apps.finance.models import Invoice, Payment, DoctorCommissionRule, DoctorCommissionEntry

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    fields = ('amount', 'payment_method', 'transaction_reference', 'created_at')

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'order', 'patient', 'branch', 'gross_amount', 'discount_amount', 'net_amount', 'paid_amount', 'dues_amount', 'is_fully_paid', 'created_at')
    list_filter = ('is_fully_paid', 'branch')
    search_fields = ('invoice_number', 'order__order_number', 'patient__full_name', 'patient__mr_number')
    inlines = [PaymentInline]
    ordering = ('-created_at',)

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'amount', 'payment_method', 'transaction_reference', 'created_at')
    list_filter = ('payment_method',)
    search_fields = ('invoice__invoice_number', 'transaction_reference')
    ordering = ('-created_at',)

@admin.register(DoctorCommissionRule)
class DoctorCommissionRuleAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'rule_type', 'percentage_rate', 'flat_fee_per_profile', 'minimum_invoice_threshold', 'is_active')
    list_filter = ('rule_type', 'is_active')
    search_fields = ('doctor__username', 'doctor__first_name', 'doctor__last_name')

@admin.register(DoctorCommissionEntry)
class DoctorCommissionEntryAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'order', 'invoice', 'billed_amount', 'commission_earned', 'is_settled', 'settlement_reference', 'created_at')
    list_filter = ('is_settled',)
    search_fields = ('doctor__username', 'order__order_number', 'settlement_reference')
    ordering = ('-created_at',)

