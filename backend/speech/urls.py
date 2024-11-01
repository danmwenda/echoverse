from django.urls import path
from . import views

urlpatterns = [
    path('speech-to-text/', views.speech_to_text, name='speech_to_text'),
    path('text-to-speech/', views.text_to_speech, name='text_to_speech'),
     path('check-task-status/<str:task_id>/', views.check_task_status, name='check_task_status'),
]
