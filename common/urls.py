from django.urls import path
from . import views

urlpatterns = [
    path('healthy/', views.HealthCheckView.as_view(), name='health-check'),
]
