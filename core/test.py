from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from .models import StudentProfile, Skill, ExchangeRequest


class ModelTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user('asha', password='Test@12345')
        self.b = User.objects.create_user('ram', password='Test@12345')
        self.skill = Skill.objects.create(
            user=self.b, skill_name='Python',
            skill_type='OFFER', category='Programming')

    def test_ut1_password_hashed(self):
        self.assertNotEqual(self.a.password, 'Test@12345')

    def test_ut2_profile(self):
        profile, _ = StudentProfile.objects.get_or_create(user=self.a)
        self.assertEqual(str(profile), 'asha')

    def test_ut3_skill(self):
        self.assertEqual(str(self.skill), 'Python - OFFER')

    def test_ut4_default_status(self):
        r = ExchangeRequest.objects.create(
            sender=self.a, receiver=self.b, requested_skill=self.skill)
        self.assertEqual(r.status, 'PENDING')

    def test_ut5_slots(self):
        now = timezone.now()
        r = ExchangeRequest.objects.create(
            sender=self.a, receiver=self.b, requested_skill=self.skill,
            slot1=now, slot2=now)
        self.assertEqual(len(r.slots), 2)