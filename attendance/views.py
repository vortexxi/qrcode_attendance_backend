from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db.models import Q
from .models import AttendanceRecord
from django.db.models import Sum
from .serializers import (
    AttendanceRecordSerializer, 
    AttendanceCreateSerializer,
    AttendanceHistorySerializer
)
from users.models import Usuario
from .utils import get_usuario_from_django_user

class QRCheckInOutView(APIView):
    """
    Endpoint para escanear QR fijo en la pared.
    
    El QR fijo contiene un código de ubicación (location_code).
    El usuario se identifica por autenticación JWT.
    
    Request body:
        - location_code: str (código del QR escaneado, ej: "entrada_principal")
        - user_agent: str (opcional)
    
    Response:
        - status: success/error
        - message: texto amigable
        - record: datos del registro creado
        - user: datos del usuario
        - time_spent: horas dentro (solo en salida)
    """

    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Obtener el perfil Usuario
        usuario = get_usuario_from_django_user(request.user)

        if not usuario:
            return Response(
                {'error': 'Perfil de usuario no encontrado'},
                status=404
            )
        
        # Buscar el perfil Usuario correspondiente
        # Por email o por username
        try:
            if usuario.email:
                user_profile = Usuario.objects.get(email=usuario.email, is_active=True)
            else:
                # Buscar por coincidencia de nombre o crear relación
                user_profile = Usuario.objects.get(
                    first_name=usuario.first_name,
                    last_name=usuario.last_name,
                    is_active=True
                )
        except Usuario.DoesNotExist:
            return Response(
                {'error': 'Perfil de usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        location_code = request.data.get('location_code')
        
        if not location_code:
            return Response(
                {'error': 'Se requiere location_code'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener último registro usando user_profile
        from .models import AttendanceRecord
        last_record = AttendanceRecord.objects.filter(
            user=user_profile  # Usar el perfil, no el django_user
        ).order_by('-timestamp').first()
        
        # Determinar entrada o salida
        if not last_record or last_record.event_type == 'exit':
            event_type = 'entry'
            message = f" Entrada registrada en {location_code}"
            
            record = AttendanceRecord.objects.create(
                user=user_profile,
                event_type=event_type,
                location_code=location_code,
                ip_address=self.get_client_ip(request),
                user_agent=request.data.get('user_agent', '')
            )
        else:
            event_type = 'exit'
            from django.utils import timezone
            time_diff = timezone.now() - last_record.timestamp
            hours = round(time_diff.total_seconds() / 3600, 2)
            message = f"Salida registrada. Tiempo dentro: {hours} horas"
            
            record = AttendanceRecord.objects.create(
                user=user_profile,
                event_type=event_type,
                location_code=location_code,
                ip_address=self.get_client_ip(request),
                user_agent=request.data.get('user_agent', ''),
                session_duration_hours=hours
            )
        
        return Response({
            'status': 'success',
            'message': message,
            'event': event_type,
            'record_id': record.id,
            'timestamp': record.timestamp,
            'user': {
                'id': user_profile.id,
                'name': str(user_profile),
                'email': user_profile.email
            }
        }, status=status.HTTP_201_CREATED)
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR')



    """
    Ver si el usuario está actualmente dentro del lugar.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        last_record = AttendanceRecord.objects.filter(
            user=user
        ).order_by('-timestamp').first()
        
        if not last_record:
            return Response({
                'status': 'no_records',
                'is_inside': False,
                'message': 'No hay registros previos'
            })
        
        is_inside = last_record.event_type == AttendanceRecord.EventType.ENTRY
        
        response_data = {
            'status': 'inside' if is_inside else 'outside',
            'is_inside': is_inside,
            'last_event': {
                'type': last_record.event_type,
                'type_display': last_record.get_event_type_display(),
                'timestamp': last_record.timestamp,
                'location': last_record.location_code
            }
        }
        
        if is_inside:
            time_inside = timezone.now() - last_record.timestamp
            hours = round(time_inside.total_seconds() / 3600, 2)
            response_data['time_inside_hours'] = hours
            response_data['entry_timestamp'] = last_record.timestamp
        
        return Response(response_data)

class CurrentSessionView(APIView):
    """
    Ver si el usuario está actualmente dentro del lugar
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Obtener el perfil Usuario a partir del DjangoUser
        usuario = get_usuario_from_django_user(request.user)
        
        if not usuario:
            return Response(
                {'error': 'Perfil de usuario no encontrado', 'detail': 'Usuario no existe o está inactivo'},
                status=404
            )
        
        last_record = AttendanceRecord.objects.filter(
            user=usuario
        ).order_by('-timestamp').first()
        
        if not last_record:
            return Response({
                'status': 'no_records',
                'is_inside': False,
                'message': 'No hay registros previos'
            })
        
        is_inside = last_record.event_type == 'entry'
        
        response_data = {
            'status': 'inside' if is_inside else 'outside',
            'is_inside': is_inside,
            'last_event': {
                'type': last_record.event_type,
                'type_display': last_record.get_event_type_display(),
                'timestamp': last_record.timestamp,
                'location': last_record.location_code
            }
        }
        
        if is_inside:
            time_inside = timezone.now() - last_record.timestamp
            hours = round(time_inside.total_seconds() / 3600, 2)
            response_data['time_inside_hours'] = hours
            response_data['entry_timestamp'] = last_record.timestamp
        
        return Response(response_data)

class UserAttendanceHistoryView(APIView):
    """
    Obtener historial de asistencias del usuario autenticado
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Obtener el perfil Usuario
        usuario = get_usuario_from_django_user(request.user)
        
        if not usuario:
            return Response(
                {'error': 'Perfil de usuario no encontrado'},
                status=404
            )
        
        # Parámetros de consulta
        limit = int(request.query_params.get('limit', 50))
        offset = int(request.query_params.get('offset', 0))
        event_type = request.query_params.get('event_type')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        # Query base usando el perfil Usuario
        queryset = AttendanceRecord.objects.filter(user=usuario)
        
        # Aplicar filtros
        if event_type and event_type in ['entry', 'exit']:
            queryset = queryset.filter(event_type=event_type)
        
        if start_date:
            queryset = queryset.filter(timestamp__date__gte=start_date)
        
        if end_date:
            queryset = queryset.filter(timestamp__date__lte=end_date)
        
        # Contar total
        total = queryset.count()
        
        # Aplicar paginación
        queryset = queryset[offset:offset + limit]
        
        # Serializar
        from .serializers import AttendanceHistorySerializer
        serializer = AttendanceHistorySerializer(queryset, many=True)
        
        return Response({
            'total': total,
            'limit': limit,
            'offset': offset,
            'records': serializer.data
        })

class UserStatisticsView(APIView):
    """
    Obtener estadísticas del usuario
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Obtener el perfil Usuario
        usuario = get_usuario_from_django_user(request.user)
        
        if not usuario:
            return Response(
                {'error': 'Perfil de usuario no encontrado'},
                status=404
            )
        
        # Total de visitas (eventos de entrada)
        total_visits = AttendanceRecord.objects.filter(
            user=usuario,
            event_type='entry'
        ).count()
        
        # Total de horas dentro
        total_hours = AttendanceRecord.objects.filter(
            user=usuario,
            event_type='exit',
            session_duration_hours__isnull=False
        ).aggregate(total=Sum('session_duration_hours'))['total'] or 0
        
        # Última visita
        last_visit = AttendanceRecord.objects.filter(
            user=usuario
        ).order_by('-timestamp').first()
        
        # Visitas hoy
        from django.utils import timezone
        today = timezone.now().date()
        visits_today = AttendanceRecord.objects.filter(
            user=usuario,
            timestamp__date=today,
            event_type='entry'
        ).count()
        
        # Visitas esta semana
        start_of_week = timezone.now() - timezone.timedelta(days=timezone.now().weekday())
        visits_week = AttendanceRecord.objects.filter(
            user=usuario,
            timestamp__date__gte=start_of_week,
            event_type='entry'
        ).count()
        
        return Response({
            'total_visits': total_visits,
            'total_hours': round(total_hours, 2),
            'average_hours_per_visit': round(total_hours / total_visits, 2) if total_visits > 0 else 0,
            'visits_today': visits_today,
            'visits_this_week': visits_week,
            'last_visit': {
                'timestamp': last_visit.timestamp if last_visit else None,
                'type': last_visit.event_type if last_visit else None
            } if last_visit else None
        })

class AdminAllRecordsView(APIView):
    """
    Endpoint para administradores: ver todos los registros.
    Requiere que el usuario sea superusuario de Django.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Verificar si el usuario es superusuario
        if not request.user.is_superuser:
            return Response(
                {'error': 'Acceso no autorizado. Se requieren privilegios de administrador.'},
                status=403
            )
        
        limit = int(request.query_params.get('limit', 100))
        offset = int(request.query_params.get('offset', 0))
        
        # Obtener todos los registros con datos del usuario
        queryset = AttendanceRecord.objects.select_related('user').all()
        total = queryset.count()
        queryset = queryset[offset:offset + limit]
        
        from .serializers import AttendanceRecordSerializer
        serializer = AttendanceRecordSerializer(queryset, many=True)
        
        return Response({
            'total': total,
            'limit': limit,
            'offset': offset,
            'records': serializer.data
        })