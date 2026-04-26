from django.test import TestCase
from django.utils import timezone
from attendance.models import AttendanceRecord
from users.models import Usuario
from decimal import Decimal

class AttendanceRecordModelTest(TestCase):
    
    def setUp(self):
        self.usuario = Usuario.objects.create(
            email='test@example.com',
            first_name='Test',
            last_name='User'
        )
    
    def test_create_entry_record(self):
        """Test crear registro de entrada"""
        record = AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry',
            location_code='entrada_principal'
        )
        
        self.assertEqual(record.user, self.usuario)
        self.assertEqual(record.event_type, 'entry')
        self.assertEqual(record.location_code, 'entrada_principal')
        self.assertIsNone(record.session_duration_hours)
        self.assertIsNotNone(record.timestamp)
    
    def test_create_exit_record_with_duration(self):
        """Test crear registro de salida con duración"""
        record = AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='exit',
            location_code='salida_principal',
            session_duration_hours=Decimal('2.5')
        )
        
        self.assertEqual(record.event_type, 'exit')
        self.assertEqual(record.session_duration_hours, Decimal('2.5'))
    
    def test_str_method(self):
        """Test método __str__"""
        record = AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry'
        )
        self.assertIn('entry', str(record))
        self.assertIn(self.usuario.email or '', str(record))
    
    def test_event_type_choices(self):
        """Test que event_type solo acepta valores válidos"""
        record = AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry'
        )
        self.assertEqual(record.event_type, 'entry')
        
        # No debería permitir valores inválidos
        with self.assertRaises(Exception):
            AttendanceRecord.objects.create(
                user=self.usuario,
                event_type='invalid'
            )
    
    def test_default_timestamp(self):
        """Test que timestamp se asigna automáticamente"""
        record = AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry'
        )
        self.assertIsNotNone(record.timestamp)
        self.assertLessEqual(record.timestamp, timezone.now())
    
    def test_ordering(self):
        """Test que los registros se ordenan por timestamp descendente"""
        record1 = AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='entry',
            timestamp=timezone.now() - timezone.timedelta(hours=2)
        )
        record2 = AttendanceRecord.objects.create(
            user=self.usuario,
            event_type='exit',
            timestamp=timezone.now()
        )
        
        records = AttendanceRecord.objects.all()
        self.assertEqual(records.first(), record2)
        self.assertEqual(records.last(), record1)