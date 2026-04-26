from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from users.models import Usuario
from django.contrib.auth.models import User as DjangoUser

class IdentifyViewTest(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('identify')
        
        # Crear usuario normal
        self.usuario = Usuario.objects.create(
            email='normal@example.com',
            first_name='Normal',
            last_name='User',
            is_active=True
        )
        
        # Crear superusuario de Django
        self.superuser = DjangoUser.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password=''
        )
    
    def test_identify_normal_user_by_email(self):
        """Test identificar usuario normal por email"""
        response = self.client.post(self.url, {'username': 'normal@example.com'})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['email'], 'normal@example.com')
        self.assertEqual(response.data['user']['user_type'], 'normal_user')
    
    def test_identify_normal_user_by_qr_id(self):
        """Test identificar usuario normal por qr_id"""
        response = self.client.post(self.url, {'username': str(self.usuario.qr_id)})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
    
    def test_identify_superuser(self):
        """Test identificar superusuario de Django"""
        response = self.client.post(self.url, {'username': 'admin@example.com'})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertTrue(response.data['user']['is_superuser'])
        self.assertEqual(response.data['user']['user_type'], 'django_superuser')
    
    def test_identify_nonexistent_user(self):
        """Test usuario inexistente"""
        response = self.client.post(self.url, {'username': 'noexiste@example.com'})
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data['error'], 'Usuario no encontrado')
    
    def test_identify_without_username(self):
        """Test sin username en body"""
        response = self.client.post(self.url, {})
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_identify_inactive_user(self):
        """Test usuario inactivo"""
        self.usuario.is_active = False
        self.usuario.save()
        
        response = self.client.post(self.url, {'username': 'normal@example.com'})
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

class MeViewTest(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('me')
        
        # Crear usuario
        self.usuario = Usuario.objects.create(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            phone='123456789',
            mobile='987654321',
            address='Calle Test 123',
            city='Madrid',
            is_active=True
        )
        
        # Crear DjangoUser y obtener token
        self.django_user = DjangoUser.objects.create_user(
            username=self.usuario.email,
            email=self.usuario.email
        )
        
        # Obtener token (simular login)
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(self.django_user)
        self.token = str(refresh.access_token)
    
    def test_get_me_authenticated(self):
        """Test obtener perfil con autenticación"""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'test@example.com')
        self.assertEqual(response.data['first_name'], 'Test')
        self.assertEqual(response.data['last_name'], 'User')
        self.assertEqual(response.data['phone'], '123456789')
        self.assertEqual(response.data['city'], 'Madrid')
    
    def test_get_me_unauthenticated(self):
        """Test sin autenticación"""
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_get_me_invalid_token(self):
        """Test con token inválido"""
        self.client.credentials(HTTP_AUTHORIZATION='Bearer token_invalido')
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)