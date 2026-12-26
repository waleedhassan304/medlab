"""Pages 57 and 58: session start with lockout and optional TOTP, password change and reset, preferences.
No SMS: password reset goes by email, MFA is a standard authenticator app code."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.accounts import mfa
from apps.compliance.audit import log_action

User = get_user_model()
MAX_FAILURES = 5
LOCK_SECONDS = 15 * 60
CHALLENGE_SECONDS = 5 * 60
RESET_SECONDS = 15 * 60
WORKSTATION = {
    'SUPER_ADMIN': 'super_admin', 'LAB_ADMIN': 'lab_admin', 'PATHOLOGIST': 'pathologist', 'TECHNOLOGIST': 'technician',
    'TECHNICIAN': 'technician', 'RECEPTIONIST': 'front_desk', 'FINANCE': 'finance', 'PHLEBOTOMIST': 'phlebotomist',
    'REFERRING_DOCTOR': 'doctor_portal', 'PATIENT': 'patient_portal',
}
PREFERENCE_SCHEMA = {
    'theme': lambda v: v in ('light', 'dark', 'system'),
    'worklist_refresh_seconds': lambda v: v in (0, 5, 30),
    'high_contrast': lambda v: isinstance(v, bool),
    'audio_alerts': lambda v: isinstance(v, bool),
    'language': lambda v: v in ('en', 'ur'),
    'font_size': lambda v: v in ('normal', 'large'),
}


class AuthThrottle(AnonRateThrottle):
    scope = 'auth'
    rate = '30/minute'


def session_payload(user):
    """Rotate the token (any older session ends) and return what the frontend stores."""
    Token.objects.filter(user=user).delete()
    token = Token.objects.create(user=user)
    branch = user.assigned_branch
    return {
        'id': user.id, 'username': user.username, 'email': user.email, 'first_name': user.first_name, 'last_name': user.last_name,
        'full_name': f'{user.first_name} {user.last_name}'.strip() or user.username, 'role': user.role,
        'role_display': user.get_role_display(), 'default_workstation': WORKSTATION.get(user.role, 'technician'),
        'employee_id': user.employee_id or '', 'council_registration_number': user.council_registration_number or '',
        'assigned_branch': {'id': branch.id, 'code': branch.code, 'name': branch.name, 'city': branch.city} if branch else None,
        'is_staff': user.is_staff, 'is_superuser': user.is_superuser, 'token': token.key,
        'mfa_enabled': bool(user.mfa_secret), 'mfa_setup_required': bool(user.is_mfa_enforced and not user.mfa_secret),
        'preferences': user.preferences or {},
    }


def lock_key(username):
    return f'login_fail:{username.lower()}'


def record_failure(username):
    key = lock_key(username)
    n = cache.get(key, 0) + 1
    cache.set(key, n, LOCK_SECONDS)
    return n


def locked(username):
    return cache.get(lock_key(username), 0) >= MAX_FAILURES


def first_factor(request, username, password):
    """Returns the user when credentials are right. Never says which part was wrong."""
    from django.contrib.auth import authenticate
    user = authenticate(request, username=username, password=password)
    if not user:
        match = User.objects.filter(email__iexact=username).first() if '@' in username else None
        user = authenticate(request, username=match.username, password=password) if match else None
    return user


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        username = str(request.data.get('username', '')).strip()
        password = str(request.data.get('password', '')).strip()
        if not username or not password:
            return Response({'error': 'Please provide both username and password.'}, status=status.HTTP_400_BAD_REQUEST)
        if locked(username):
            log_action(request, 'auth.login_locked', 'User', {'username': username[:60]})
            return Response({'error': 'Too many failed attempts. Try again in 15 minutes.'}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        user = first_factor(request, username, password)
        if not user:
            record_failure(username)
            log_action(request, 'auth.login_failed', 'User', {'username': username[:60]})
            return Response({'error': 'Invalid credentials or locked account.'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            log_action(request, 'auth.login_blocked', 'User', {'username': username[:60]}, actor=user)
            return Response({'error': 'Invalid credentials or locked account.'}, status=status.HTTP_401_UNAUTHORIZED)
        if user.mfa_secret:
            challenge = signing.dumps({'u': user.id}, salt='mfa-challenge')
            return Response({'mfa_required': True, 'challenge_id': challenge})
        cache.delete(lock_key(username))
        log_action(request, 'auth.login', 'User', {'username': user.username}, actor=user)
        return Response(session_payload(user))


class MfaVerifyView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        try:
            data = signing.loads(str(request.data.get('challenge_id', '')), salt='mfa-challenge', max_age=CHALLENGE_SECONDS)
        except signing.BadSignature:
            return Response({'error': 'Verification expired. Sign in again.'}, status=status.HTTP_401_UNAUTHORIZED)
        user = User.objects.filter(pk=data['u'], is_active=True).first()
        if not user or not user.mfa_secret:
            return Response({'error': 'Verification failed.'}, status=status.HTTP_401_UNAUTHORIZED)
        if locked(user.username):
            return Response({'error': 'Too many failed attempts. Try again in 15 minutes.'}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        secret = signing.loads(user.mfa_secret, salt='mfa-secret')
        step = mfa.verify(secret, request.data.get('code'))
        replay_key = f'mfa_used:{user.id}:{step}'
        if step is None or cache.get(replay_key):
            n = record_failure(user.username)
            log_action(request, 'auth.mfa_failed', 'User', {'username': user.username}, actor=user)
            return Response({'error': 'Invalid verification code.', 'attempts_left': max(MAX_FAILURES - n, 0)}, status=status.HTTP_401_UNAUTHORIZED)
        cache.set(replay_key, 1, 120)  # a code works once
        cache.delete(lock_key(user.username))
        log_action(request, 'auth.login', 'User', {'username': user.username, 'mfa': True}, actor=user)
        return Response(session_payload(user))


class AuthedView(APIView):
    permission_classes = [permissions.IsAuthenticated]


class ChangePasswordView(AuthedView):
    def post(self, request):
        user = request.user
        if not user.check_password(str(request.data.get('current_password', ''))):
            return Response({'error': 'Current password is wrong.'}, status=status.HTTP_400_BAD_REQUEST)
        new = str(request.data.get('new_password', ''))
        if new == request.data.get('current_password'):
            raise ValidationError({'new_password': 'Choose a different password.'})
        try:
            validate_password(new, user)
        except DjangoValidationError as e:
            raise ValidationError({'new_password': list(e.messages)})
        user.set_password(new)
        user.save(update_fields=['password'])
        Token.objects.filter(user=user).delete()
        log_action(request, 'auth.password_change', user)
        return Response({'status': 'SUCCESS', 'message': 'Password changed. Please sign in again.'})


class SignOutEverywhereView(AuthedView):
    """shortcut: one token per user, so this ends every session including this one. Per-device sessions need a session table."""

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        log_action(request, 'auth.sign_out_everywhere', request.user)
        return Response({'status': 'SUCCESS'})


class PreferencesView(AuthedView):
    def get(self, request):
        return Response(request.user.preferences or {})

    def put(self, request):
        if not isinstance(request.data, dict):
            raise ValidationError({'error': 'An object is required.'})
        clean = {}
        for k, v in request.data.items():
            if k not in PREFERENCE_SCHEMA or not PREFERENCE_SCHEMA[k](v):
                raise ValidationError({k: 'Unknown preference or invalid value.'})
            clean[k] = v
        if request.user.role in ('TECHNICIAN', 'TECHNOLOGIST') and clean.get('audio_alerts') is False:
            raise ValidationError({'audio_alerts': 'STAT chime cannot be disabled for bench staff.'})
        request.user.preferences = {**(request.user.preferences or {}), **clean}
        request.user.save(update_fields=['preferences'])
        return Response(request.user.preferences)


class MfaManageView(AuthedView):
    """setup returns a secret for the authenticator app. enable proves the app works. disable needs password and a code."""

    def post(self, request, action):
        user = request.user
        if action == 'setup':
            if user.mfa_secret:
                return Response({'error': 'MFA is already enabled.'}, status=status.HTTP_409_CONFLICT)
            secret = mfa.new_secret()
            return Response({'secret': secret, 'uri': mfa.provisioning_uri(secret, user.username), 'pending': signing.dumps(secret, salt='mfa-pending')})
        if action == 'enable':
            try:
                secret = signing.loads(str(request.data.get('pending', '')), salt='mfa-pending', max_age=600)
            except signing.BadSignature:
                raise ValidationError({'error': 'Setup expired. Start again.'})
            if mfa.verify(secret, request.data.get('code')) is None:
                raise ValidationError({'code': 'Code does not match. Check the time on your phone.'})
            user.mfa_secret = signing.dumps(secret, salt='mfa-secret')
            user.save(update_fields=['mfa_secret'])
            log_action(request, 'auth.mfa_enabled', user)
            return Response({'status': 'SUCCESS'})
        if action == 'disable':
            if user.is_mfa_enforced:
                return Response({'error': 'MFA is required for your account.'}, status=status.HTTP_403_FORBIDDEN)
            if not user.mfa_secret or not user.check_password(str(request.data.get('password', ''))):
                raise ValidationError({'error': 'Password is wrong or MFA is not enabled.'})
            if mfa.verify(signing.loads(user.mfa_secret, salt='mfa-secret'), request.data.get('code')) is None:
                raise ValidationError({'code': 'Invalid code.'})
            user.mfa_secret = ''
            user.save(update_fields=['mfa_secret'])
            log_action(request, 'auth.mfa_disabled', user)
            return Response({'status': 'SUCCESS'})
        return Response({'error': 'Unknown action.'}, status=status.HTTP_404_NOT_FOUND)


class PasswordResetRequestView(APIView):
    """Always answers the same way so it cannot be used to find accounts. The token dies when the password changes."""
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        ident = str(request.data.get('identifier', '')).strip()
        user = User.objects.filter(is_active=True).filter(username__iexact=ident).first() or (User.objects.filter(is_active=True, email__iexact=ident).first() if '@' in ident else None)
        if user and user.email:
            token = signing.dumps({'u': user.id, 'h': user.password[-12:]}, salt='pwreset')
            base = getattr(settings, 'PASSWORD_RESET_URL', 'http://localhost:3000/reset')
            try:
                send_mail('MedLab LIMS password reset', f'Use this link within 15 minutes to choose a new password:\n{base}?token={token}\nIf you did not ask for this, ignore this email.',
                          getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@medlab.pk'), [user.email], fail_silently=True)
            except Exception:
                pass
            log_action(request, 'auth.password_reset_requested', user, actor=user)
        return Response({'message': 'If the account exists, a reset link has been emailed.'})


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        try:
            data = signing.loads(str(request.data.get('token', '')), salt='pwreset', max_age=RESET_SECONDS)
        except signing.BadSignature:
            return Response({'error': 'This reset link is invalid or has expired.'}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(pk=data['u'], is_active=True).first()
        if not user or user.password[-12:] != data['h']:
            return Response({'error': 'This reset link is invalid or has expired.'}, status=status.HTTP_400_BAD_REQUEST)
        new = str(request.data.get('new_password', ''))
        try:
            validate_password(new, user)
        except DjangoValidationError as e:
            raise ValidationError({'new_password': list(e.messages)})
        user.set_password(new)
        user.save(update_fields=['password'])
        Token.objects.filter(user=user).delete()
        cache.delete(lock_key(user.username))
        log_action(request, 'auth.password_reset', user, actor=user)
        return Response({'status': 'SUCCESS'})
