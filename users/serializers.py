from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from .models import Usuario


class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = "__all__"
        read_only_fields = ["id", "qr_id", "created_at"]

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Serializer que permite autenticación con:
    - qr_id (UUID)
    - email
    - id (UUID)
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Cambiar el nombre del campo para que sea más claro
        self.fields['username'] = serializers.CharField(
            label="Identificador",
            help_text="Puede ser: qr_id, email o id del usuario"
        )
        # Hacer que password no sea requerido
        self.fields['password'].required = False
        self.fields['password'].allow_blank = True
    
    def validate(self, attrs):
        # Asignar password vacío para evitar error
        attrs['password'] = ''
        
        # El username puede ser qr_id, email o id
        return super().validate(attrs)
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        # Agregar información adicional al token (opcional)
        token['qr_id'] = str(user.qr_id)
        token['email'] = user.email
        token['first_name'] = user.first_name
        token['last_name'] = user.last_name
        
        return token



# class PuntoControlSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = PuntoControl
#         fields = "__all__"
#         read_only_fields = ["id", "qr_id"]

# class AsistenciaSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Asistencia
#         fields = "__all__"
#         read_only_fields = ["id", "timestamp"]