import json
import numpy as np
import wave
import torch
import io
import logging
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
from gtts import gTTS
from pydub import AudioSegment
from django_ratelimit.decorators import ratelimit
from gtts.lang import tts_langs 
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

            # Process the audio data synchronously
            input_values = processor(torch.tensor(audio_data), return_tensors="pt", padding="longest").input_values
            with torch.no_grad():
                logits = model(input_values).logits
            predicted_ids = torch.argmax(logits, dim=-1)
            transcription = processor.batch_decode(predicted_ids)[0]

            return JsonResponse({'status': 'Completed', 'transcription': transcription})

        except Exception as e:
            logger.error(f"Error processing audio file: {e}")
            return JsonResponse({'error': 'Audio processing failed'}, status=500)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def text_to_speech(request):
    if request.method == 'POST':
        try:
            # Get JSON body
            body = json.loads(request.body)
            text = body.get('text')
            language = body.get('language', 'en')
            tld = body.get('tld', 'us')

            logger.debug("Language: %s", language)

            if text:
                # Validate language code
                if language not in tts_langs():
                    logger.warning("Invalid language code: %s", language)
                    return JsonResponse({'error': 'Invalid language code'}, status=400)

                # Generate audio using gTTS
                tts = gTTS(text=text, lang=language, tld=tld)
                audio_file = io.BytesIO()  # Create a new BytesIO object
                tts.write_to_fp(audio_file)
                audio_file.seek(0)  # Reset file pointer to the beginning

                # Return the audio as an HTTP response
                response = HttpResponse(audio_file.getvalue(), content_type="audio/mpeg")  # Use getvalue() instead of directly passing audio_file
                response['Content-Disposition'] = 'inline; filename="output.mp3"'
                response['Content-Length'] = audio_file.getbuffer().nbytes  # Set content length for streaming
                return response
            else:
                logger.warning("Text is required but was not provided.")
                return JsonResponse({'error': 'Text is required'}, status=400)

        except json.JSONDecodeError:
            logger.error("JSON decode error: Invalid JSON format")
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            logger.error(f"Error in text to speech: {e}")
            return JsonResponse({'error': 'Text to speech processing failed', 'details': str(e)}, status=500)

    return JsonResponse({'error': 'Invalid request'}, status=400)