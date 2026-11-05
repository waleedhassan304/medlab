import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Branch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=20, unique=True)),
                ('name', models.CharField(max_length=200)),
                ('branch_type', models.CharField(choices=[('MAIN_HUB', 'Main Processing Hub'), ('REGIONAL_HUB', 'Regional Reference Hub'), ('SATELLITE', 'Satellite Testing Lab'), ('COLLECTION_CENTER', 'Collection Center / Kiosk')], default='MAIN_HUB', max_length=30)),
                ('city', models.CharField(max_length=100)),
                ('address', models.TextField()),
                ('phone', models.CharField(max_length=50)),
                ('email', models.EmailField(blank=True, max_length=254, null=True)),
                ('phc_license_number', models.CharField(blank=True, max_length=100, null=True)),
                ('phc_license_expiry', models.DateField(blank=True, null=True)),
                ('daily_capacity', models.IntegerField(default=500)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]

