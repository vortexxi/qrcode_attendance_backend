from django.urls import path
from .views import ScanQRView, MeView

urlpatterns = [
    path("scan/", ScanQRView.as_view(), name="scan-qr"),
    path("me/", MeView.as_view(), name="me"),
]