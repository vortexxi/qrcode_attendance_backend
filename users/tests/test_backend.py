from django.test import TestCase
from django.contrib.auth.models import User as DjangoUser
from users.backends import QRIDBackend
from users.models import Usuario

class QRIDBackendTest(TestCase):
    
    def setUp(self):
        self.backend = QRIDBackend()
        
        # Crear usuario en tabla Usuario
        self.usuario = Usuario.objects.create(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            is_active=True
        )
        
        # Crear DjangoUser correspondiente
        self.django_user = DjangoUser.objects.create_user(
            username=self.usuario.email,
            email=self.usuario.email,
            password=''
        )
    
    def test_authenticate_by_email(self):
        """Test autenticación por email"""
        user = self.backend.authenticate(None, username='test@example.com')
        self.assertIsNotNone(user)
        self.assertEqual(user.email, 'test@example.com')
    
    def test_authenticate_by_qr_id(self):
        """Test autenticación por qr_id"""
        user = self.backend.authenticate(None, username=str(self.usuario.qr_id))
        self.assertIsNotNone(user)
        self.assertEqual(user.qr_id, self.usuario.qr_id)
    
    def test_authenticate_by_id(self):
        """Test autenticación por id numérico"""
        user = self.backend.authenticate(None, username=str(self.usuario.id))
        self.assertIsNotNone(user)
        self.assertEqual(user.id, self.usuario.id)
    
    def test_authenticate_inactive_user(self):
        """Test que usuario inactivo no se autentica"""
        self.usuario.is_active = False
        self.usuario.save()
        
        user = self.backend.authenticate(None, username='test@example.com')
        self.assertIsNone(user)
    
    def test_authenticate_nonexistent_user(self):
        """Test usuario inexistente"""
        user = self.backend.authenticate(None, username='noexiste@example.com')
        self.assertIsNone(user)
    
    def test_authenticate_without_username(self):
        """Test sin username"""
        user = self.backend.authenticate(None, username=None)
        self.assertIsNone(user)
    
    def test_get_user(self):
        """Test obtener usuario por ID"""
        user = self.backend.get_user(self.usuario.id)
        self.assertIsNotNone(user)
        self.assertEqual(user.id, self.usuario.id)
    
    def test_get_nonexistent_user(self):
        """Test obtener usuario inexistente"""
        user = self.backend.get_user(99999)
        self.assertIsNone(user)