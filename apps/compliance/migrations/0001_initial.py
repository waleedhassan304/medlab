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
            name='QualityControlRun',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('control_lot_number', models.CharField(default='PC-9912', max_length=60)),
                ('control_level', models.CharField(default='Level 2 (Normal/Target)', max_length=50)),
                ('target_mean', models.DecimalField(decimal_places=3, max_digits=10)),
                ('standard_deviation', models.DecimalField(decimal_places=3, max_digits=10)),
                ('measured_value', models.DecimalField(decimal_places=3, max_digits=10)),
                ('z_score', models.DecimalField(decimal_places=2, max_digits=6)),
                ('westgard_rule_evaluation', models.CharField(default='All rules passed', max_length=200)),
                ('is_in_control', models.BooleanField(default=True)),
                ('corrective_action', models.TextField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('analyte', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='qc_runs', to='catalog.analyte')),
                ('technician', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='AdverseIncident',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('incident_number', models.CharField(max_length=50, unique=True)),
                ('severity', models.CharField(choices=[('MINOR', 'Minor (Near-Miss)'), ('MODERATE', 'Moderate (Delayed Report / Redraw)'), ('CRITICAL', 'Critical (Adverse Clinical Deviation)')], default='MINOR', max_length=30)),
                ('title', models.CharField(max_length=250)),
                ('description', models.TextField()),
                ('immediate_action_taken', models.TextField()),
                ('root_cause_analysis', models.TextField(blank=True, null=True)),
                ('capa_plan', models.TextField(blank=True, null=True)),
                ('is_resolved', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('branch', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='branches.branch')),
                ('reported_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]

