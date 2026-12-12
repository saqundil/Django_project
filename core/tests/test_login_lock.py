"""H7 في تقرير الفحص: قفل الدخول بعد محاولات خاطئة (django-axes).
5 محاولات خاطئة لنفس اسم المستخدم من نفس الجهاز ← قفل 30 دقيقة لهذا الاسم من هذا الجهاز، برسالة عربية،
والمدير يفك القفل من "الحسابات المقفولة" (core/admin.py: LoginLockAdmin)."""
from datetime import timedelta
from io import StringIO

from axes.models import AccessAttempt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from ..models import AuditLog, LoginLock

LOGIN = '/dashboard/login/'
OFFICE = '192.168.1.20'
SHOP = '192.168.1.30'


class LoginLockTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.seller = User.objects.create_user('khaled', password='correct-pass-1', is_staff=True)
        cls.other = User.objects.create_user('mahmoud', password='correct-pass-2', is_staff=True)

    def login(self, username, password, ip=OFFICE, **extra):
        self.client.logout()
        return self.client.post(LOGIN, {'username': username, 'password': password, 'next': '/dashboard/'},
                                REMOTE_ADDR=ip, **extra)

    def fail(self, times, username='khaled', ip=OFFICE, **extra):
        for _ in range(times):
            self.login(username, 'wrong', ip, **extra)

    def assert_logged_in(self, response):
        self.assertEqual(response.status_code, 302, 'الدخول بكلمة المرور الصحيحة يجب أن ينجح')
        self.assertIn('_auth_user_id', self.client.session)

    def assert_locked(self, response):
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, 'الدخول موقوف مؤقتًا', status_code=429)
        self.assertContains(response, '30 دقيقة', status_code=429)
        self.assertContains(response, 'اطلب من المدير فك القفل', status_code=429)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_settings(self):
        self.assertEqual(settings.AXES_FAILURE_LIMIT, 5)
        self.assertEqual(settings.AXES_COOLOFF_TIME, timedelta(minutes=30))
        self.assertEqual(settings.AXES_LOCKOUT_PARAMETERS, [['username', 'ip_address']])

    def test_four_failures_still_allow_login(self):
        self.fail(4)
        self.assert_logged_in(self.login('khaled', 'correct-pass-1'))

    def test_fifth_failure_locks_even_correct_password(self):
        self.fail(4)
        self.assert_locked(self.login('khaled', 'wrong'))
        self.assert_locked(self.login('khaled', 'correct-pass-1'))

    def test_lock_is_per_username_and_device(self):
        self.fail(5)
        self.assert_logged_in(self.login('mahmoud', 'correct-pass-2'))            # زميل على نفس الجهاز
        self.assert_logged_in(self.login('khaled', 'correct-pass-1', ip=SHOP))    # نفس الاسم من جهاز آخر

    def test_forged_forwarded_header_does_not_bypass(self):
        """X-Forwarded-For يكتبه أي جهاز: لا يُقرأ (AXES_IPWARE_META_PRECEDENCE_ORDER)."""
        for n in range(5):
            self.login('khaled', 'wrong', HTTP_X_FORWARDED_FOR=f'10.9.9.{n}')
        self.assert_locked(self.login('khaled', 'correct-pass-1', HTTP_X_FORWARDED_FOR='10.9.9.99'))

    def test_lock_expires_after_30_minutes(self):
        self.fail(5)
        AccessAttempt.objects.update(attempt_time=timezone.now() - timedelta(minutes=29))
        self.assert_locked(self.login('khaled', 'correct-pass-1'))
        AccessAttempt.objects.update(attempt_time=timezone.now() - timedelta(minutes=31))
        self.assert_logged_in(self.login('khaled', 'correct-pass-1'))

    def test_successful_login_resets_counter(self):
        self.fail(4)
        self.assert_logged_in(self.login('khaled', 'correct-pass-1'))
        self.fail(4)
        self.assert_logged_in(self.login('khaled', 'correct-pass-1'))

    def test_reset_command_for_superuser_locked_out(self):
        """README: إن قُفل حساب المدير نفسه: python manage.py axes_reset_username <الاسم>."""
        self.fail(5)
        call_command('axes_reset_username', 'khaled', stdout=StringIO())
        self.assert_logged_in(self.login('khaled', 'correct-pass-1'))


class UnlockPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('setup_roles', stdout=StringIO())
        User = get_user_model()
        cls.manager = User.objects.create_user('manager', password='x', is_staff=True)
        cls.manager.groups.add(Group.objects.get(name='مدير'))
        cls.accountant = User.objects.create_user('accountant', password='x', is_staff=True)
        cls.accountant.groups.add(Group.objects.get(name='محاسب'))
        cls.seller = User.objects.create_user('khaled', password='correct-pass-1', is_staff=True)
        cls.seller.groups.add(Group.objects.get(name='بائع'))

    def lock_seller(self):
        for _ in range(5):
            self.client.post(LOGIN, {'username': 'khaled', 'password': 'wrong'}, REMOTE_ADDR=OFFICE)
        return LoginLock.objects.get(username='khaled')

    def test_list_shows_locked_account(self):
        lock = self.lock_seller()
        self.assertIsNotNone(lock.locked_until)
        self.client.force_login(self.manager)
        page = self.client.get(reverse('admin:core_loginlock_changelist'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'khaled')
        self.assertContains(page, OFFICE)
        self.assertContains(page, 'مقفول حتى')
        self.assertContains(page, 'فك القفل عن الحسابات المحددة')
        self.assertContains(self.client.get(reverse('admin:index')), reverse('admin:core_loginlock_changelist'))

    def test_manager_unlocks_and_it_is_audited(self):
        lock = self.lock_seller()
        self.client.force_login(self.manager)
        response = self.client.post(reverse('admin:core_loginlock_changelist'),
                                    {'action': 'unlock', '_selected_action': [lock.pk]}, follow=True)
        self.assertContains(response, 'فُكّ القفل عن 1 حساب.')
        self.assertFalse(AccessAttempt.objects.exists())
        log = AuditLog.objects.get(action=AuditLog.Action.DELETE)
        self.assertEqual((log.user, log.changes['unlock']['username']), (self.manager, 'khaled'))
        self.client.logout()
        response = self.client.post(LOGIN, {'username': 'khaled', 'password': 'correct-pass-1'},
                                    REMOTE_ADDR=OFFICE)
        self.assertEqual(response.status_code, 302)

    def test_others_cannot_unlock(self):
        lock = self.lock_seller()
        for user in (self.accountant, self.seller):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse('admin:core_loginlock_changelist')).status_code, 403)
                self.client.post(reverse('admin:core_loginlock_changelist'),
                                 {'action': 'unlock', '_selected_action': [lock.pk]})
                self.assertTrue(AccessAttempt.objects.filter(pk=lock.pk).exists())

    def test_no_add_or_edit(self):
        lock = self.lock_seller()
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse('admin:core_loginlock_add')).status_code, 403)
        page = self.client.get(reverse('admin:core_loginlock_change', args=[lock.pk]))
        self.assertNotContains(page, 'name="_save"')

    def test_password_is_not_stored(self):
        self.lock_seller()
        self.assertNotIn('wrong', AccessAttempt.objects.get().post_data)
