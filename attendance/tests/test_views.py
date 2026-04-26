from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from users.models import Usuario
from attendance.models import AttendanceRecord
from django.contrib.auth.models import User as DjangoUser

class QRCheckInOutViewTest(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('attendance:qr-scan')
        
        # Crear usuario
        self.usuario = Usuario.objects.create(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            is_active=True
        )
        
        # Crear DjangoUser y obtener token
        self.django_user = DjangoUser.objects.create_user(
            username=self.usuario.email,
            email=self.usuario.email
        )
        refresh = RefreshToken.for_user(self.django_user)
        self.token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
    
    def test_entry_record(self):
        """Test registrar entrada"""
        response = self.client.post(self.url, {
            'location_code': 'entrada_principal'
        })
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'success')
        self.assertEqual(response.data['event'], 'entry')
        self.assertIn('Entrada registrada', response.data['message'])
        
        # Verificar en base de datos
        record = AttendanceRecord.objects.first()
        self.assertEqual(record.user, self.usuario)
        self.assertEqual(record.event_type, 'entry')
        self.assertEqual(record.location_code, 'entrada_principal')
    
    def test_exit_record(self):
        """Test registrar salida después de entrada"""
        # Primero crear entrada
        AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry',
            location_code='entrada_principal',
            timestamp=timezone.now() - timezone.timedelta(hours=1)
        )
        
        # Registrar salida
        response = self.client.post(self.url, {
            'location_code': 'salida_principal'
        })
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['event'], 'exit')
        self.assertIn('Salida registrada', response.data['message'])
        self.assertIn('time_spent_hours', response.data)
        
        # Verificar en base de datos
        record = AttendanceRecord.objects.last()
        self.assertEqual(record.event_type, 'exit')
        self.assertIsNotNone(record.session_duration_hours)
    
    def test_without_location_code(self):
        """Test sin location_code"""
        response = self.client.post(self.url, {})
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_unauthenticated(self):
        """Test sin autenticación"""
        self.client.credentials()
        response = self.client.post(self.url, {'location_code': 'entrada'})
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_user_without_profile(self):
        """Test DjangoUser sin perfil Usuario"""
        # Crear DjangoUser sin Usuario asociado
        orphan_django = DjangoUser.objects.create_user(
            username='orphan@example.com',
            email='orphan@example.com'
        )
        refresh = RefreshToken.for_user(orphan_django)
        token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.post(self.url, {'location_code': 'entrada'})
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

class CurrentSessionViewTest(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('attendance:current-session')
        
        # Crear usuario
        self.usuario = Usuario.objects.create(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            is_active=True
        )
        
        self.django_user = DjangoUser.objects.create_user(
            username=self.usuario.email,
            email=self.usuario.email
        )
        refresh = RefreshToken.for_user(self.django_user)
        self.token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
    
    def test_no_records(self):
        """Test sin registros previos"""
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'no_records')
        self.assertFalse(response.data['is_inside'])
    
    def test_inside_status(self):
        """Test usuario dentro (entrada registrada)"""
        AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry',
            timestamp=timezone.now() - timezone.timedelta(minutes=30)
        )
        
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'inside')
        self.assertTrue(response.data['is_inside'])
        self.assertIn('time_inside_hours', response.data)
    
    def test_outside_status(self):
        """Test usuario fuera (salida registrada)"""
        AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry',
            timestamp=timezone.now() - timezone.timedelta(hours=2)
        )
        AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='exit',
            timestamp=timezone.now() - timezone.timedelta(minutes=30)
        )
        
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'outside')
        self.assertFalse(response.data['is_inside'])

class UserAttendanceHistoryViewTest(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('attendance:user-history')
        
        # Crear usuario
        self.usuario = Usuario.objects.create(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            is_active=True
        )
        
        self.django_user = DjangoUser.objects.create_user(
            username=self.usuario.email,
            email=self.usuario.email
        )
        refresh = RefreshToken.for_user(self.django_user)
        self.token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        # Crear registros de prueba
        for i in range(5):
            AttendanceRecord.objects.create(
                user=self.usuario,
                event_type='entry' if i % 2 == 0 else 'exit',
                location_code='entrada_principal',
                timestamp=timezone.now() - timezone.timedelta(days=i)
            )
    
    def test_get_history(self):
        """Test obtener historial"""
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 5)
        self.assertEqual(len(response.data['records']), 5)
    
    def test_history_with_limit(self):
        """Test historial con límite"""
        response = self.client.get(self.url, {'limit': 3})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['records']), 3)
    
    def test_history_with_offset(self):
        """Test historial con paginación"""
        response = self.client.get(self.url, {'limit': 2, 'offset': 2})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['records']), 2)
    
    def test_history_filter_by_event_type(self):
        """Test filtrar por tipo de evento"""
        response = self.client.get(self.url, {'event_type': 'entry'})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for record in response.data['records']:
            self.assertEqual(record['event_type'], 'entry')
    
    def test_history_filter_by_date_range(self):
        """Test filtrar por rango de fechas"""
        today = timezone.now().date()
        response = self.client.get(self.url, {
            'start_date': today - timezone.timedelta(days=2),
            'end_date': today
        })
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

class UserStatisticsViewTest(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('attendance:user-statistics')
        
        # Crear usuario
        self.usuario = Usuario.objects.create(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            is_active=True
        )
        
        self.django_user = DjangoUser.objects.create_user(
            username=self.usuario.email,
            email=self.usuario.email
        )
        refresh = RefreshToken.for_user(self.django_user)
        self.token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        # Crear registros de prueba
        for i in range(3):
            AttendanceRecord.objects.create(
                user=self.usuario,
                event_type='entry',
                timestamp=timezone.now() - timezone.timedelta(days=i)
            )
            AttendanceRecord.objects.create(
                user=self.usuario,
                event_type='exit',
                session_duration_hours=2.5,
                timestamp=timezone.now() - timezone.timedelta(days=i, hours=-2)
            )
    
    def test_get_statistics(self):
        """Test obtener estadísticas"""
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_visits'], 3)
        self.assertEqual(response.data['total_hours'], 7.5)  # 3 * 2.5
        self.assertEqual(response.data['average_hours_per_visit'], 2.5)
    
    def test_statistics_without_records(self):
        """Test estadísticas sin registros"""
        # Crear nuevo usuario sin registros
        nuevo_usuario = Usuario.objects.create(
            email='new@example.com',
            first_name='New',
            last_name='User'
        )
        nuevo_django = DjangoUser.objects.create_user(
            username=nuevo_usuario.email,
            email=nuevo_usuario.email
        )
        refresh = RefreshToken.for_user(nuevo_django)
        token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_visits'], 0)
        self.assertEqual(response.data['total_hours'], 0)
        self.assertEqual(response.data['average_hours_per_visit'], 0)

class AdminAllRecordsViewTest(TestCase):
    
    def setUp(self):
        self.client = APIClient()
        self.url = reverse('attendance:admin-all')
        
        # Crear usuario normal
        self.usuario = Usuario.objects.create(
            email='user@example.com',
            first_name='Normal',
            last_name='User'
        )
        
        # Crear superusuario de Django
        self.superuser = DjangoUser.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password=''
        )
        
        # Crear registros de prueba
        for i in range(10):
            AttendanceRecord.objects.create(
                user=self.usuario,
                event_type='entry',
                location_code=f'location_{i}'
            )
    
    def test_admin_access_with_superuser(self):
        """Test acceso con superusuario"""
        refresh = RefreshToken.for_user(self.superuser)
        token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 10)
        self.assertEqual(len(response.data['records']), 10)
    
    def test_admin_access_with_normal_user(self):
        """Test acceso denegado para usuario normal"""
        refresh = RefreshToken.for_user(self.superuser)
        token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_admin_pagination(self):
        """Test paginación en admin"""
        refresh = RefreshToken.for_user(self.superuser)
        token = str(refresh.access_token)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.get(self.url, {'limit': 5, 'offset': 5})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 10)
        self.assertEqual(len(response.data['records']), 5)
    
    def test_admin_unauthenticated(self):
        """Test sin autenticación"""
        self.client.credentials()
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)