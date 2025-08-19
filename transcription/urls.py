from django.urls import path
from . import views

urlpatterns = [
    path('transcribe/', views.TranscribeView.as_view(), name='transcribe'),
    path('transcribe/<uuid:task_id>/stream/', views.TranscribeStreamView.as_view(), name='transcribe-stream'),
    path('transcribe/<uuid:task_id>/', views.TranscriptionStatusView.as_view(), name='transcribe-status'),
]
