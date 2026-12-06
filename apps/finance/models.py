from django.db import models

class PaymentMethod(models.TextChoices):
    CASH = 'CASH', 'Cash'
    CARD = 'CARD', 'Credit / Debit Card POS'
    JAZZCASH = 'JAZZCASH', 'JazzCash Mobile Wallet'
    EASYPAISA = 'EASYPAISA', 'EasyPaisa Mobile Wallet'
    BANK_TRANSFER = 'BANK_TRANSFER', 'Direct Bank Transfer / IBFT'
    INSURANCE = 'INSURANCE', 'Corporate / Insurance Direct Billing'

class CorporateClient(models.Model):
    """Corporate or insurance panel account (page 55)."""
    CLIENT_TYPES = [('CORPORATE', 'Corporate panel'), ('INSURANCE', 'Insurance')]
    name = models.CharField(max_length=200, unique=True)
    client_type = models.CharField(max_length=20, choices=CLIENT_TYPES, default='CORPORATE')
    contract_discount_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    contact_email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Invoice(models.Model):
    invoice_number = models.CharField(max_length=60, unique=True)
    order = models.OneToOneField('clinical.DiagnosticOrder', on_delete=models.CASCADE, related_name='invoice')
    patient = models.ForeignKey('clinical.Patient', on_delete=models.CASCADE, related_name='invoices')
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='invoices')
    cashier = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    gross_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_reason = models.CharField(max_length=200, blank=True, null=True)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    dues_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    is_fully_paid = models.BooleanField(default=False)
    corporate_client = models.ForeignKey('CorporateClient', on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    claim_status = models.CharField(max_length=20, blank=True, default='', help_text='DRAFT, SUBMITTED, APPROVED, REJECTED or PAID for corporate claims')
    employee_ref = models.CharField(max_length=60, blank=True, default='')
    preauth_ref = models.CharField(max_length=60, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.invoice_number} (Net: PKR {self.net_amount})"

class Payment(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=30, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    transaction_reference = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.payment_method}: PKR {self.amount}"

class CommissionRuleType(models.TextChoices):
    PERCENTAGE = 'PERCENTAGE', 'Percentage of Net Revenue'
    FLAT_FEE = 'FLAT_FEE', 'Flat Fee Per Profile'
    TIERED = 'TIERED', 'Tiered Referral Volume'

class DoctorCommissionRule(models.Model):
    doctor = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='commission_rules')
    rule_type = models.CharField(max_length=30, choices=CommissionRuleType.choices, default=CommissionRuleType.PERCENTAGE)
    percentage_rate = models.DecimalField(max_digits=5, decimal_places=2, default=15.00)
    flat_fee_per_profile = models.DecimalField(max_digits=8, decimal_places=2, default=200.00)
    minimum_invoice_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=1000.00)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Rule for {self.doctor.get_full_name() or self.doctor.username}: {self.rule_type}"

class DoctorCommissionEntry(models.Model):
    doctor = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='commission_entries')
    order = models.ForeignKey('clinical.DiagnosticOrder', on_delete=models.CASCADE, related_name='commission_entries')
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='commission_entries')
    billed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission_earned = models.DecimalField(max_digits=12, decimal_places=2)
    is_settled = models.BooleanField(default=False)
    settlement_reference = models.CharField(max_length=100, blank=True, null=True)
    payout_batch = models.ForeignKey('PayoutBatch', on_delete=models.SET_NULL, null=True, blank=True, related_name='entries')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.doctor.username}: PKR {self.commission_earned} (Order #{self.order.order_number})"



class PayoutBatch(models.Model):
    """One bulk doctor settlement run (page 14)."""
    reference = models.CharField(max_length=60, unique=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='payout_batches')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    entry_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.reference


class DailyCashClose(models.Model):
    """End-of-day cash reconciliation, one per branch per day (pages 11 and 37)."""
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='cash_closes')
    business_date = models.DateField()
    expected_amount = models.DecimalField(max_digits=12, decimal_places=2)
    counted_amount = models.DecimalField(max_digits=12, decimal_places=2)
    variance = models.DecimalField(max_digits=12, decimal_places=2)
    notes = models.CharField(max_length=300, blank=True)
    closed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    closed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['branch', 'business_date'], name='one_cash_close_per_branch_day')]

    def __str__(self):
        return f"{self.branch.code} {self.business_date}"


class Expense(models.Model):
    """Money the branch spent (rent, salaries, reagents ...). Feeds the profit and loss page."""
    CATEGORIES = [('RENT', 'Rent'), ('SALARIES', 'Salaries'), ('UTILITIES', 'Utilities'), ('REAGENTS', 'Reagents and consumables'),
                  ('EQUIPMENT', 'Equipment and maintenance'), ('MARKETING', 'Marketing'), ('OTHER', 'Other')]
    branch = models.ForeignKey('branches.Branch', on_delete=models.CASCADE, related_name='expenses')
    category = models.CharField(max_length=20, choices=CATEGORIES, default='OTHER')
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_on = models.DateField()
    recorded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class CommissionAgent(models.Model):
    """Marketing agent paid a percentage of the net bill of the orders they bring in."""
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True, default='')
    percentage_rate = models.DecimalField(max_digits=5, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class AgentCommissionEntry(models.Model):
    agent = models.ForeignKey(CommissionAgent, on_delete=models.PROTECT, related_name='entries')
    order = models.OneToOneField('clinical.DiagnosticOrder', on_delete=models.CASCADE, related_name='agent_entry')
    billed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission_earned = models.DecimalField(max_digits=12, decimal_places=2)
    is_settled = models.BooleanField(default=False)
    settlement_reference = models.CharField(max_length=100, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
