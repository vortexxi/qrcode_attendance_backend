# apps/users/backends.py
from django.contrib.auth.backends import BaseBackend
from .models import Usuario

class QRIDBackend(BaseBackend):
    """
    Backend que funciona con el modelo Usuario
    """
    
    def authenticate(self, request, username=None, **kwargs):
        if not username:
            return None
        
        # Buscar por email
        try:
            return Usuario.objects.get(email=username, is_active=True)
        except Usuario.DoesNotExist:
            pass
        # Buscar por qr_id
        try:
            return Usuario.objects.get(qr_id=username, is_active=True)
        except (Usuario.DoesNotExist, ValueError):
            pass
        # Buscar por id (el AutoField que Django creó)
        try:
            return Usuario.objects.get(id=int(username), is_active=True)
        except (Usuario.DoesNotExist, ValueError, TypeError):
            pass    
        return None
    
    def get_user(self, user_id):
        try:
            return Usuario.objects.get(pk=user_id)
        except Usuario.DoesNotExist:
            return None