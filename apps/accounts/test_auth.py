import datetime

from django.core import signing
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.accounts import mfa
from apps.accounts.models import User
from apps.branches.models import Branch

PW = 'Str0ngPass#2026'


class TotpTests(SimpleTestCase):
    def test_rfc6238_vector(self):
        secret = 'GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ'  # ASCII 12345678901234567890
        self.assertEqual(mfa.code_at(secret, 59 // 30), '287082')

    def test_window_and_garbage(self):
        s = mfa.new_secret()
        now = 1_700_000_000
        code = mfa.code_at(s, now // 30)
        self.assertEqual(mfa.verify(s, code, now=now), now // 30)
        self.assertIsNotNone(mfa.verify(s, code, now=now + 30))
        self.assertIsNone(mfa.verify(s, code, now=now + 120))
        self.assertIsNone(mfa.verify(s, 'abcdef', now=now))
        self.assertIsNone(mfa.verify(s, '', now=now))


class AuthBase(TestCase):
    def setUp(self):
        cache.clear()
        self.b = Branch.objects.create(code='B1', name='B', city='L', address='a', phone='1')
        self.user = User.objects.create_user(username='sam', password=PW, role='TECHNICIAN', assigned_branch=self.b, email='sam@x.pk')

    def login(self, password=PW, username='sam'):
        return APIClient().post('/api/auth/login/', {'username': username, 'password': password}, format='json')

    def authed(self):
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Token ' + self.login().json()['token'])
        return c


class LoginTests(AuthBase):
    def test_login_rotates_token(self):
        a = self.login().json()['token']
        b = self.login().json()['token']
        self.assertNotEqual(a, b)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Token ' + a)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)

    def test_error_does_not_leak_hint_or_account_state(self):
        r = self.login('wrong')
        self.assertEqual(r.status_code, 401)
        self.assertNotIn('MedLab2026', r.json()['error'])
        self.assertEqual(self.login('x', username='ghost').json()['error'], r.json()['error'])

    def test_lockout_after_five_failures(self):
        for _ in range(5):
            self.login('wrong')
        r = self.login()  # correct password but locked
        self.assertEqual(r.status_code, 429)

    def test_expired_token_rejected(self):
        token = self.login().json()['token']
        Token.objects.filter(key=token).update(created=timezone.now() - datetime.timedelta(hours=13))
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Token ' + token)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)
        self.assertFalse(Token.objects.filter(key=token).exists())

    def test_inactive_user_gets_same_error(self):
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.login().status_code, 401)


class MfaTests(AuthBase):
    def enable(self, c):
        s = c.post('/api/me/mfa/setup/').json()
        code = mfa.code_at(s['secret'], int(timezone.now().timestamp()) // 30)
        r = c.post('/api/me/mfa/enable/', {'pending': s['pending'], 'code': code}, format='json')
        return s['secret'], r

    def test_enable_then_login_needs_code_once(self):
        secret, r = self.enable(self.authed())
        self.assertEqual(r.status_code, 200)
        first = self.login().json()
        self.assertTrue(first['mfa_required'])
        self.assertNotIn('token', first)
        step = int(timezone.now().timestamp()) // 30
        code = mfa.code_at(secret, step)
        ok = APIClient().post('/api/auth/mfa/verify/', {'challenge_id': first['challenge_id'], 'code': code}, format='json')
        self.assertEqual(ok.status_code, 200)
        self.assertIn('token', ok.json())
        replay = APIClient().post('/api/auth/mfa/verify/', {'challenge_id': self.login().json()['challenge_id'], 'code': code}, format='json')
        self.assertEqual(replay.status_code, 401)

    def test_wrong_code_and_tampered_challenge(self):
        self.enable(self.authed())
        ch = self.login().json()['challenge_id']
        self.assertEqual(APIClient().post('/api/auth/mfa/verify/', {'challenge_id': ch, 'code': '000000'}, format='json').status_code, 401)
        self.assertEqual(APIClient().post('/api/auth/mfa/verify/', {'challenge_id': ch + 'x', 'code': '000000'}, format='json').status_code, 401)

    def test_secret_is_not_stored_in_plain_text(self):
        secret, _ = self.enable(self.authed())
        self.user.refresh_from_db()
        self.assertNotIn(secret, self.user.mfa_secret)

    def test_wrong_enable_code_rejected(self):
        c = self.authed()
        s = c.post('/api/me/mfa/setup/').json()
        self.assertEqual(c.post('/api/me/mfa/enable/', {'pending': s['pending'], 'code': '123456'}, format='json').status_code, 400)

    def test_disable_needs_password_and_code_and_enforced_blocks(self):
        c = self.authed()
        secret, _ = self.enable(c)
        code = mfa.code_at(secret, int(timezone.now().timestamp()) // 30)
        self.assertEqual(c.post('/api/me/mfa/disable/', {'password': 'bad', 'code': code}, format='json').status_code, 400)
        self.assertEqual(c.post('/api/me/mfa/disable/', {'password': PW, 'code': code}, format='json').status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.mfa_secret, '')


class PasswordTests(AuthBase):
    def test_change_password_validates_and_revokes_session(self):
        c = self.authed()
        self.assertEqual(c.post('/api/me/password/', {'current_password': 'no', 'new_password': 'Another#Pass2026'}, format='json').status_code, 400)
        self.assertEqual(c.post('/api/me/password/', {'current_password': PW, 'new_password': '123'}, format='json').status_code, 400)
        self.assertEqual(c.post('/api/me/password/', {'current_password': PW, 'new_password': 'Another#Pass2026'}, format='json').status_code, 200)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)
        self.assertEqual(self.login('Another#Pass2026').status_code, 200)

    def test_reset_flow_single_use_and_non_enumerating(self):
        c = APIClient()
        a = c.post('/api/auth/password/reset-request/', {'identifier': 'sam'}, format='json').json()
        b = c.post('/api/auth/password/reset-request/', {'identifier': 'nobody'}, format='json').json()
        self.assertEqual(a, b)
        token = signing.dumps({'u': self.user.id, 'h': self.user.password[-12:]}, salt='pwreset')
        self.assertEqual(c.post('/api/auth/password/reset/', {'token': token, 'new_password': 'Fresh#Pass2026'}, format='json').status_code, 200)
        self.assertEqual(c.post('/api/auth/password/reset/', {'token': token, 'new_password': 'Fresh#Pass2027'}, format='json').status_code, 400)
        self.assertEqual(self.login('Fresh#Pass2026').status_code, 200)

    def test_bad_reset_token(self):
        self.assertEqual(APIClient().post('/api/auth/password/reset/', {'token': 'junk', 'new_password': 'Fresh#Pass2026'}, format='json').status_code, 400)

    def test_sign_out_everywhere(self):
        c = self.authed()
        self.assertEqual(c.post('/api/me/sign-out-everywhere/').status_code, 200)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)


class PreferenceTests(AuthBase):
    def test_valid_and_invalid(self):
        c = self.authed()
        self.assertEqual(c.put('/api/me/preferences/', {'language': 'ur', 'high_contrast': True}, format='json').json()['language'], 'ur')
        self.assertEqual(c.put('/api/me/preferences/', {'language': 'xx'}, format='json').status_code, 400)
        self.assertEqual(c.put('/api/me/preferences/', {'theme': 'dark'}, format='json').json()['theme'], 'dark')
        self.assertEqual(c.put('/api/me/preferences/', {'theme': 'pink'}, format='json').status_code, 400)
        self.assertEqual(c.put('/api/me/preferences/', {'is_admin': True}, format='json').status_code, 400)

    def test_bench_staff_cannot_mute_stat_alerts(self):
        self.assertEqual(self.authed().put('/api/me/preferences/', {'audio_alerts': False}, format='json').status_code, 400)
