import uuid
from django.db import models


class Usuario(models.Model):
    qr_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    last_name = models.CharField(max_length=100, null=True, blank=True)
    first_name = models.CharField(max_length=100, null=True, blank=True)

    address = models.CharField(max_length=255, null=True, blank=True)
    numb = models.CharField(max_length=25, null=True, blank=True)

    cp = models.CharField(max_length=10, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)

    phone = models.CharField(max_length=35, null=True, blank=True)
    mobile = models.CharField(max_length=35, null=True, blank=True)

    email = models.EmailField(null=True, blank=True)

    registration_date = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip() or str(self.qr_id)
    
# class PuntoControl(models.Model):
#     name = models.CharField(max_length=100)
#     qr_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

#     def __str__(self):
#         return self.name
    
# class Asistencia(models.Model):
#     usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)
#     punto = models.ForeignKey(PuntoControl, on_delete=models.CASCADE)

#     timestamp = models.DateTimeField(auto_now_add=True)

#     tipo = models.CharField(
#         max_length=10,
#         choices=[
#             ("entrada", "Entrada"),
#             ("salida", "Salida"),
#         ],
#     )

#     def __str__(self):
#         return f"{self.usuario} - {self.tipo} - {self.timestamp}"