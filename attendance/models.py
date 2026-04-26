from django.db import models
from django.utils import timezone
from users.models import Usuario 

class AttendanceRecord(models.Model):
    """
    Tabla de registros de entrada/salida
    """
    
    class EventType(models.TextChoices):
        ENTRY = 'entry', 'Entrada'
        EXIT = 'exit', 'Salida'
    
    # Campos principales
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        Usuario, 
        on_delete=models.CASCADE, 
        related_name='attendance_records',
        db_index=True
    )
    event_type = models.CharField(
        max_length=10, 
        choices=EventType.choices,
        db_index=True
    )
    timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True
    )
    
    # Metadatos
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    location_code = models.CharField(max_length=50, blank=True)
    
    # Duración de la sesión (solo para eventos de salida)
    session_duration_hours = models.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Duración de la sesión en horas (calculada al hacer exit)"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'attendance_records'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['event_type', 'timestamp']),
        ]
    
    def __str__(self):
        user_name = self.user.first_name or self.user.email or str(self.user.id)
        return f"{user_name} - {self.event_type} - {self.timestamp}"