from users.models import Usuario
import uuid

def get_usuario_from_django_user(django_user):
    """
    Convierte un DjangoUser en tu modelo Usuario.
    Maneja usuarios con y sin email.
    """
    if not django_user or not django_user.is_authenticated:
        return None
    
    # 1. Buscar por email (si existe)
    if django_user.email:
        try:
            return Usuario.objects.get(email=django_user.email, is_active=True)
        except Usuario.DoesNotExist:
            pass
    
    # 2. Buscar por qr_id (si el username es un UUID)
    try:
        uuid.UUID(django_user.username)
        return Usuario.objects.get(qr_id=django_user.username, is_active=True)
    except (ValueError, Usuario.DoesNotExist):
        pass
    
    # 3. Buscar por id numérico (si el username es un número)
    if django_user.username.isdigit():
        try:
            return Usuario.objects.get(id=int(django_user.username), is_active=True)
        except (Usuario.DoesNotExist, ValueError):
            pass
    
    # 4. Buscar por combinación de nombre (último recurso)
    if django_user.first_name and django_user.last_name:
        try:
            return Usuario.objects.get(
                first_name=django_user.first_name,
                last_name=django_user.last_name,
                is_active=True
            )
        except Usuario.DoesNotExist:
            pass
    
    return None