from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth import authenticate
from django.contrib.auth.models import User as DjangoUser
from rest_framework import status
from django.utils import timezone
from .serializers import CustomTokenObtainPairSerializer
from .models import Usuario
from rest_framework.permissions import IsAuthenticated


class ScanQRView(APIView):
    def post(self, request):
        qr_id = request.data.get("qr_id")

        if not qr_id:
            return Response(
                {"error": "qr_id requerido"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            usuario = Usuario.objects.get(qr_id=qr_id)

            # Registrar asistencia
            return Response(
                {
                    "message": "Usuario encontrado",
                    "usuario": f"{usuario.first_name} {usuario.last_name}",
                }
            )

        except Usuario.DoesNotExist:
            return Response(
                {"error": "Usuario no encontrado"},
                status=status.HTTP_404_NOT_FOUND,
           )
        
class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Endpoint de identificación/autenticación.
    
    Recibe:
        - username: qr_id, email o id del usuario
    
    Devuelve:
        - access: JWT access token
        - refresh: JWT refresh token
        - user: datos básicos del usuario
    """
    serializer_class = CustomTokenObtainPairSerializer
    
    def post(self, request, *args, **kwargs):
        # Obtener el identificador
        identifier = request.data.get('username')
        
        if not identifier:
            return Response(
                {'error': 'Se requiere un identificador (qr_id, email o id)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Buscar el usuario
        user = None
        
        # Buscar por qr_id
        try:
            user = Usuario.objects.get(qr_id=identifier, is_active=True)
        except (Usuario.DoesNotExist, ValueError):
            pass
        
        # Buscar por email
        if not user:
            try:
                user = Usuario.objects.get(email=identifier, is_active=True)
            except Usuario.DoesNotExist:
                pass
        
        # Buscar por id (UUID)
        if not user:
            try:
                user = Usuario.objects.get(id=identifier, is_active=True)
            except (Usuario.DoesNotExist, ValueError):
                pass
        
        # Si no se encontró usuario
        if not user:
            return Response(
                {'error': 'No se encontró un usuario con ese identificador'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Generar tokens JWT
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': {
                'id': str(user.id),
                'qr_id': str(user.qr_id),
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'full_name': f"{user.first_name} {user.last_name}".strip()
            }
        }, status=status.HTTP_200_OK)
    
class IdentifyView(APIView):
    """
    Endpoint que crea/obtiene un usuario de Django y genera el token
    """
    permission_classes = []
    
    def post(self, request):
        identifier = request.data.get('username')
        
        if not identifier:
            return Response(
                {'error': 'Se requiere username (qr_id, email o id)'},
                status=400
            )
        
        # Buscar en tu modelo Usuario
        user_profile = None
        
        # Buscar por email
        try:
            user_profile = Usuario.objects.get(email=identifier, is_active=True)
        except Usuario.DoesNotExist:
            pass
        
        # Buscar por qr_id
        if not user_profile:
            try:
                user_profile = Usuario.objects.get(qr_id=identifier, is_active=True)
            except Usuario.DoesNotExist:
                pass
        
        # Buscar por id
        if not user_profile:
            try:
                user_profile = Usuario.objects.get(id=int(identifier), is_active=True)
            except (Usuario.DoesNotExist, ValueError):
                pass
        
        if not user_profile:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=404
            )
        
        # Crear o obtener el usuario de Django (para SimpleJWT)
        # SimpleJWT requiere un modelo que herede de AbstractBaseUser
        # Como solución, usamos el email como username
        django_user, created = DjangoUser.objects.get_or_create(
            username=user_profile.email or str(user_profile.qr_id),
            defaults={
                'email': user_profile.email or '',
                'first_name': user_profile.first_name or '',
                'last_name': user_profile.last_name or '',
                'is_active': True
            }
        )
        
        # Actualizar email si es necesario
        if user_profile.email and django_user.email != user_profile.email:
            django_user.email = user_profile.email
            django_user.save()
        
        # Generar token usando el usuario de Django
        refresh = RefreshToken.for_user(django_user)
        
        # Guardar el ID del perfil en el token (opcional)
        refresh['profile_id'] = user_profile.id
        
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': {
                'id': user_profile.id,
                'qr_id': str(user_profile.qr_id),
                'email': user_profile.email,
                'first_name': user_profile.first_name,
                'last_name': user_profile.last_name,
                'full_name': str(user_profile)
            }
        })

class MeView(APIView):
    """
    Obtener datos del usuario autenticado
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from attendance.utils import get_usuario_from_django_user
        usuario = get_usuario_from_django_user(request.user)
        
        if not usuario:
            return Response(
                {'error': 'Perfil de usuario no encontrado'},
                status=404
            )
        
        return Response({
            'id': usuario.id,
            'qr_id': str(usuario.qr_id),
            'email': usuario.email,
            'first_name': usuario.first_name,
            'last_name': usuario.last_name,
            'full_name': str(usuario),
            'phone': usuario.phone,
            'mobile': usuario.mobile,
            'address': usuario.address,
            'city': usuario.city,
            'registration_date': usuario.registration_date,
            'created_at': usuario.created_at
        })
    
# class ScanQRView(APIView):
#     def post(self, request):
#         user_qr = request.data.get("user_qr")
#         point_qr = request.data.get("point_qr")

#         if not user_qr or not point_qr:
#             return Response(
#                 {"error": "QRs requeridos"},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         try:
#             usuario = Usuario.objects.get(qr_id=user_qr)
#             punto = PuntoControl.objects.get(qr_id=point_qr)

#             # 🔍 Buscar última asistencia
#             ultima = Asistencia.objects.filter(usuario=usuario).order_by("-timestamp").first()

#             if not ultima or ultima.tipo == "salida":
#                 tipo = "entrada"
#             else:
#                 tipo = "salida"

#             asistencia = Asistencia.objects.create(
#                 usuario=usuario,
#                 punto=punto,
#                 tipo=tipo,
#                 timestamp=timezone.now(),
#             )

#             return Response({
#                 "message": f"{tipo} registrada",
#                 "usuario": str(usuario),
#                 "hora": asistencia.timestamp,
#             })

#         except Usuario.DoesNotExist:
#             return Response({"error": "Usuario no encontrado"}, status=404)

#         except PuntoControl.DoesNotExist:
#             return Response({"error": "Punto no encontrado"}, status=404)