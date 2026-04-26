# apps/attendance/serializers.py
from rest_framework import serializers
from .models import AttendanceRecord
from users.models import Usuario

class UsuarioSimpleSerializer(serializers.ModelSerializer):
    """Serializer básico de usuario para incluir en respuestas"""
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Usuario
        fields = ['id', 'first_name', 'last_name', 'email', 'qr_id']
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()

class AttendanceRecordSerializer(serializers.ModelSerializer):
    """Serializer principal para registros de asistencia"""
    user_detail = UsuarioSimpleSerializer(source='user', read_only=True)
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    
    class Meta:
        model = AttendanceRecord
        fields = [
            'id', 'user', 'user_detail', 'event_type', 'event_type_display',
            'timestamp', 'ip_address', 'user_agent', 'location_code',
            'session_duration_hours', 'created_at'
        ]
        read_only_fields = ['id', 'timestamp', 'created_at']

class AttendanceCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear registros (entrada/salida)"""
    
    class Meta:
        model = AttendanceRecord
        fields = ['event_type', 'location_code', 'ip_address', 'user_agent']
    
    def validate(self, data):
        """Validaciones adicionales si son necesarias"""
        return data

class AttendanceHistorySerializer(serializers.ModelSerializer):
    """Serializer simplificado para historial"""
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    
    class Meta:
        model = AttendanceRecord
        fields = ['id', 'event_type', 'event_type_display', 'timestamp', 'session_duration_hours', 'location_code']