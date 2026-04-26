from django.test import TestCase
from django.core.exceptions import ValidationError
from users.models import Usuario
import uuid

class UsuarioModelTest(TestCase):
    
    def setUp(self):
        self.usuario_data = {
            'email': 'test@example.com',
            'first_name': 'Juan',
            'last_name': 'Pérez',
            'phone': '123456789',
            'mobile': '987654321',
            'is_active': True
        }
    
    def test_create_usuario(self):
        """Test crear usuario correctamente"""
        usuario = Usuario.objects.create(**self.usuario_data)
        
        self.assertEqual(usuario.email, 'test@example.com')
        self.assertEqual(usuario.first_name, 'Juan')
        self.assertEqual(usuario.last_name, 'Pérez')
        self.assertTrue(usuario.is_active)
        self.assertIsNotNone(usuario.qr_id)
        self.assertIsInstance(usuario.qr_id, uuid.UUID)
    
    def test_qr_id_unique(self):
        """Test que qr_id sea único"""
        usuario1 = Usuario.objects.create(email='test1@example.com')
        usuario2 = Usuario.objects.create(email='test2@example.com')
        
        self.assertNotEqual(usuario1.qr_id, usuario2.qr_id)
    
    def test_str_method(self):
        """Test método __str__"""
        usuario = Usuario.objects.create(
            first_name='María',
            last_name='García',
            email='maria@example.com'
        )
        self.assertEqual(str(usuario), 'María García')
    
    def test_str_method_without_name(self):
        """Test __str__ cuando no hay nombre"""
        usuario = Usuario.objects.create(email='only@example.com')
        self.assertEqual(str(usuario), str(usuario.qr_id))
    
    def test_email_optional(self):
        """Test que email puede ser nulo"""
        usuario = Usuario.objects.create(first_name='Sin Email')
        self.assertIsNone(usuario.email)
    
    def test_is_active_default(self):
        """Test que is_active por defecto es True"""
        usuario = Usuario.objects.create(email='active@example.com')
        self.assertTrue(usuario.is_active)