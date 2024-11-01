import torch
import numpy as np
import wave
import io
import os
import logging
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
from gtts import gTTS
from pydub import AudioSegment
from .tasks import process_speech_to_text
from django_ratelimit.decorators import ratelimit
from celery.result import AsyncResult

# Load models
model = Wav2Vec2ForCTC.from_pretrained("facebook/wav2vec2-large-960h")
processor = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-large-960h")

# Configure logger
logger = logging.getLogger(__name__)

@csrf_exempt
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def speech_to_text(request):
    if request.method == 'POST' and request.FILES.get('audio'):
        audio_file = request.FILES['audio']
        
        # Convert audio to WAV format if needed
        try:
            if audio_file.name.endswith('.mp3'):
                audio = AudioSegment.from_file(io.BytesIO(audio_file.read()), format='mp3')
                wav_data = io.BytesIO()
                audio.export(wav_data, format='wav')
                wav_data.seek(0)
            else:
                wav_data = audio_file

            # Read WAV data
            with wave.open(wav_data, 'rb') as wf:
                audio_data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)

            # Asynchronously process the audio data
            result = process_speech_to_text.delay(audio_data.tolist())
            return JsonResponse({'status': 'Processing', 'task_id': result.id})

        except Exception as e:
            logger.error(f"Error processing audio file: {e}")
            return JsonResponse({'error': 'Audio processing failed'}, status=500)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def text_to_speech(request):
    if request.method == 'POST':
        text = request.POST.get('text')
        language = request.POST.get('language', 'en')  # Default to English if not specified
        
        if text:
            try:
                tts = gTTS(text=text, lang=language)
                audio_file = io.BytesIO()
                tts.save(audio_file)
                audio_file.seek(0)  # Reset the file pointer to the beginning

                # Send the audio data as an attachment
                response = HttpResponse(audio_file.read(), content_type='audio/mpeg')
                response['Content-Disposition'] = 'attachment; filename="output.mp3"'
                
                return response
            except ValueError:
                return JsonResponse({'error': 'Invalid language code'}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
@ratelimit(key='ip', rate='5/m', method='GET', block=True)
def check_task_status(request, task_id):
    """
    Check the status of a Celery task using the provided task ID.
    """
    result = AsyncResult(task_id)

    if result.ready():
        response = {
            'task_id': result.id,
            'status': result.status,
            'result': result.result if result.successful() else None,
            'error': str(result.result) if result.failed() else None
        }
    else:
        response = {
            'task_id': result.id,
            'status': result.status,
            'result': None,
            'error': None
        }

    return JsonResponse(response)