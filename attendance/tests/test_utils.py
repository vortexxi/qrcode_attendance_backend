# apps/attendance/tests/test_utils.py
from django.test import TestCase
from django.contrib.auth.models import User as DjangoUser
from attendance.utils import get_usuario_from_django_user
from users.models import Usuario

class GetUsuarioFromDjangoUserTest(TestCase):
    
    def setUp(self):
        # Crear Usuario con email
        self.usuario_with_email = Usuario.objects.create(
            email='user@example.com',
            first_name='User',
            last_name='WithEmail',
            is_active=True
        )
        
        # Crear Usuario sin email
        self.usuario_without_email = Usuario.objects.create(
            first_name='User',
            last_name='WithoutEmail',
            is_active=True
        )
        
        # Crear DjangoUsers correspondientes
        self.django_user_with_email = DjangoUser.objects.create_user(
            username=self.usuario_with_email.email,
            email=self.usuario_with_email.email
        )
        
        self.django_user_without_email = DjangoUser.objects.create_user(
            username=str(self.usuario_without_email.qr_id),
            first_name='User',
            last_name='WithoutEmail'
        )
    
    def test_get_by_email(self):
        """Test obtener Usuario por email del DjangoUser"""
        result = get_usuario_from_django_user(self.django_user_with_email)
        self.assertEqual(result, self.usuario_with_email)
    
    def test_get_by_qr_id(self):
        """Test obtener Usuario por qr_id en username"""
        result = get_usuario_from_django_user(self.django_user_without_email)
        self.assertEqual(result, self.usuario_without_email)
    
    def test_get_nonexistent(self):
        """Test DjangoUser sin Usuario asociado"""
        django_user = DjangoUser.objects.create_user(
            username='noexiste@example.com',
            email='noexiste@example.com'
        )
        result = get_usuario_from_django_user(django_user)
        self.assertIsNone(result)
    
    def test_get_with_none(self):
        """Test con None"""
        result = get_usuario_from_django_user(None)
        self.assertIsNone(result)
    
    def test_get_inactive_user(self):
        """Test Usuario inactivo"""
        self.usuario_with_email.is_active = False
        self.usuario_with_email.save()
        
        result = get_usuario_from_django_user(self.django_user_with_email)
        self.assertIsNone(result)