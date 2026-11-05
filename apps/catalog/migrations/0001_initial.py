import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Department',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('code', models.CharField(max_length=20, unique=True)),
                ('description', models.TextField(blank=True, null=True)),
                ('head_of_department', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Profile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=50, unique=True)),
                ('name', models.CharField(max_length=200)),
                ('standard_price', models.DecimalField(decimal_places=2, default=0.0, max_digits=10)),
                ('loinc_code', models.CharField(blank=True, max_length=50, null=True)),
                ('specimen_type', models.CharField(default='EDTA Whole Blood', max_length=100)),
                ('turnaround_minutes', models.IntegerField(default=120)),
                ('is_auto_verify', models.BooleanField(default=False)),
                ('is_active', models.BooleanField(default=True)),
                ('department', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='profiles', to='catalog.department')),
            ],
        ),
        migrations.CreateModel(
            name='Analyte',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=50, unique=True)),
                ('name', models.CharField(max_length=200)),
                ('unit', models.CharField(blank=True, max_length=50, null=True)),
                ('loinc_code', models.CharField(blank=True, max_length=50, null=True)),
                ('decimal_precision', models.IntegerField(default=1)),
                ('default_price', models.DecimalField(decimal_places=2, default=0.0, max_digits=10)),
                ('delta_check_threshold', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True)),
                ('delta_timeframe_hours', models.IntegerField(default=72)),
                ('department', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='analytes', to='catalog.department')),
                ('profile', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='analytes', to='catalog.profile')),
            ],
        ),
        migrations.CreateModel(
            name='ReferenceInterval',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('gender', models.CharField(choices=[('ALL', 'All'), ('M', 'Male'), ('F', 'Female')], default='ALL', max_length=10)),
                ('age_min_years', models.IntegerField(default=0)),
                ('age_max_years', models.IntegerField(default=120)),
                ('normal_low', models.DecimalField(blank=True, decimal_places=3, max_digits=10, null=True)),
                ('normal_high', models.DecimalField(blank=True, decimal_places=3, max_digits=10, null=True)),
                ('critical_low', models.DecimalField(blank=True, decimal_places=3, max_digits=10, null=True)),
                ('critical_high', models.DecimalField(blank=True, decimal_places=3, max_digits=10, null=True)),
                ('text_range', models.CharField(blank=True, max_length=150, null=True)),
                ('analyte', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reference_intervals', to='catalog.analyte')),
            ],
        ),
    ]

