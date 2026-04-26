# apps/attendance/urls.py
from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    # Endpoint principal de escaneo
    path('scan/', views.QRCheckInOutView.as_view(), name='qr-scan'),
    
    # Estado actual del usuario
    path('current-session/', views.CurrentSessionView.as_view(), name='current-session'),
    
    # Historial del usuario
    path('history/', views.UserAttendanceHistoryView.as_view(), name='user-history'),
    
    # Estadísticas del usuario
    path('statistics/', views.UserStatisticsView.as_view(), name='user-statistics'),
    
    # Admin: todos los registros
    path('admin/all/', views.AdminAllRecordsView.as_view(), name='admin-all'),
]