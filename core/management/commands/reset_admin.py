from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.branches.models import Branch, BranchType

User = get_user_model()

class Command(BaseCommand):
    help = "Resets or creates the Super Admin user credentials"

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, default='admin', help='Admin username')
        parser.add_argument('--password', type=str, default='MedLab2026!', help='Admin password')

    def handle(self, *args, **options):
        username = options['username']
        password = options['password']

        # Ensure default branch exists
        branch, _ = Branch.objects.get_or_create(
            code="LHR-HUB-01",
            defaults={
                "name": "Lahore Main Hub",
                "branch_type": BranchType.MAIN_HUB,
                "city": "Lahore"
            }
        )

        user, created = User.objects.get_or_create(username=username)
        user.email = "admin@medlab.pk"
        user.first_name = "Tariq"
        user.last_name = "Masood"
        user.role = "SUPER_ADMIN"
        user.employee_id = "EMP-1001"
        user.assigned_branch = branch
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.set_password(password)
        user.save()

        action = "Created" if created else "Updated & Reset"
        self.stdout.write(self.style.SUCCESS(
            f"==> Successfully {action} Super Admin user!\n"
            f"    Username: {username}\n"
            f"    Password: {password}\n"
            f"    is_staff: {user.is_staff}\n"
            f"    is_superuser: {user.is_superuser}\n"
            f"    is_active: {user.is_active}"
        ))

