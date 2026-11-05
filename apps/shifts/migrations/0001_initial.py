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
            name='ShiftRoster',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(db_index=True)),
                ('shift_type', models.CharField(choices=[('MORNING', 'Morning (07:00 - 15:00)'), ('EVENING', 'Evening (15:00 - 23:00)'), ('NIGHT', 'Night (23:00 - 07:00)'), ('CUSTOM', 'Custom Rotation')], default='MORNING', max_length=20)),
                ('bench_name', models.CharField(default='Hematology Station 1', max_length=100)),
                ('is_published', models.BooleanField(default=True)),
                ('branch', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='shift_rosters', to='branches.branch')),
                ('department', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='catalog.department')),
                ('staff_member', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='scheduled_shifts', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='ShiftAttendance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('clock_in_time', models.DateTimeField(blank=True, null=True)),
                ('clock_out_time', models.DateTimeField(blank=True, null=True)),
                ('is_late', models.BooleanField(default=False)),
                ('overtime_hours', models.DecimalField(decimal_places=2, default=0.0, max_digits=5)),
                ('handover_notes', models.TextField(blank=True, null=True)),
                ('roster', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='attendance', to='shifts.shiftroster')),
            ],
        ),
    ]

