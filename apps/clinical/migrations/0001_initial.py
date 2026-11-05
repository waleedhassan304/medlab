import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('branches', '0001_initial'),
        ('catalog', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Patient',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('mr_number', models.CharField(max_length=50, unique=True)),
                ('full_name', models.CharField(max_length=200)),
                ('father_or_husband_name', models.CharField(blank=True, max_length=200, null=True)),
                ('gender', models.CharField(choices=[('M', 'Male'), ('F', 'Female'), ('O', 'Other')], max_length=10)),
                ('date_of_birth', models.DateField(blank=True, null=True)),
                ('age_years', models.IntegerField(default=0)),
                ('cnic', models.CharField(blank=True, db_index=True, max_length=30, null=True)),
                ('phone_number', models.CharField(db_index=True, max_length=30)),
                ('secondary_phone', models.CharField(blank=True, max_length=30, null=True)),
                ('email', models.EmailField(blank=True, max_length=254, null=True)),
                ('address', models.TextField(blank=True, null=True)),
                ('city', models.CharField(default='Lahore', max_length=100)),
                ('known_allergies', models.TextField(blank=True, null=True)),
                ('clinical_history', models.TextField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('registered_branch', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='patients', to='branches.branch')),
                ('user_account', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='patient_profile', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='DiagnosticOrder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('order_number', models.CharField(max_length=50, unique=True)),
                ('doctor_name_free_text', models.CharField(blank=True, max_length=200, null=True)),
                ('priority', models.CharField(choices=[('ROUTINE', 'Routine'), ('URGENT', 'Urgent'), ('STAT', 'STAT (Emergency)')], default='ROUTINE', max_length=20)),
                ('status', models.CharField(choices=[('ORDERED', 'Ordered'), ('COLLECTED', 'Sample Collected'), ('IN_PROCESS', 'In Laboratory Process'), ('VERIFIED', 'Verified & Ready'), ('DELIVERED', 'Delivered to Patient'), ('CANCELLED', 'Cancelled')], default='ORDERED', max_length=20)),
                ('clinical_notes', models.TextField(blank=True, null=True)),
                ('icd10_code', models.CharField(blank=True, max_length=50, null=True)),
                ('total_amount', models.DecimalField(decimal_places=2, default=0.0, max_digits=12)),
                ('discount_amount', models.DecimalField(decimal_places=2, default=0.0, max_digits=12)),
                ('net_payable', models.DecimalField(decimal_places=2, default=0.0, max_digits=12)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('analytes', models.ManyToManyField(blank=True, to='catalog.analyte')),
                ('branch', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='orders', to='branches.branch')),
                ('patient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='orders', to='clinical.patient')),
                ('profiles', models.ManyToManyField(blank=True, to='catalog.profile')),
                ('referring_doctor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='referred_orders', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Specimen',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('barcode', models.CharField(max_length=60, unique=True)),
                ('tube_type', models.CharField(default='EDTA Whole Blood', max_length=100)),
                ('collected_at', models.DateTimeField(blank=True, null=True)),
                ('received_at_bench', models.DateTimeField(blank=True, null=True)),
                ('status', models.CharField(choices=[('PENDING_DRAW', 'Pending Blood Draw'), ('COLLECTED', 'Collected by Phlebotomist'), ('RECEIVED_BENCH', 'Accessioned at Bench'), ('REJECTED', 'Specimen Rejected'), ('PROCESSED', 'Processed & Stored')], default='PENDING_DRAW', max_length=30)),
                ('rejection_reason', models.CharField(blank=True, max_length=250, null=True)),
                ('rejection_code', models.CharField(blank=True, max_length=50, null=True)),
                ('collector', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='collected_specimens', to=settings.AUTH_USER_MODEL)),
                ('department', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='catalog.department')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='specimens', to='clinical.diagnosticorder')),
                ('technician_receiver', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='received_specimens', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Result',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('measured_value', models.CharField(max_length=100)),
                ('numeric_value', models.DecimalField(blank=True, decimal_places=3, max_digits=12, null=True)),
                ('unit', models.CharField(blank=True, max_length=50, null=True)),
                ('reference_range_display', models.CharField(blank=True, max_length=150, null=True)),
                ('is_critical_high', models.BooleanField(default=False)),
                ('is_critical_low', models.BooleanField(default=False)),
                ('is_abnormal', models.BooleanField(default=False)),
                ('delta_flag', models.BooleanField(default=False)),
                ('delta_previous_value', models.CharField(blank=True, max_length=100, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('verified_at', models.DateTimeField(blank=True, null=True)),
                ('analyte', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='catalog.analyte')),
                ('specimen', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='results', to='clinical.specimen')),
                ('technician', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='entered_results', to=settings.AUTH_USER_MODEL)),
                ('verified_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='verified_results', to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]

