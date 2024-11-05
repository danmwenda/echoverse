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
logging.basicConfig(level=logging.DEBUG)

@csrf_exempt
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def speech_to_text(request):
    logger.info("Received request for speech-to-text.")
    if request.method == 'POST' and request.FILES.get('audio'):
        audio_file = request.FILES['audio']
        
        # Convert audio to WAV format if needed
        try:
            if audio_file.name.endswith('.mp3'):
                logger.debug("Converting MP3 file to WAV format.")
                audio = AudioSegment.from_file(io.BytesIO(audio_file.read()), format='mp3')
                wav_data = io.BytesIO()
                audio.export(wav_data, format='wav')
                wav_data.seek(0)
            else:
                wav_data = audio_file
                logger.debug("Using WAV format directly.")

            # Read WAV data
            with wave.open(wav_data, 'rb') as wf:
                audio_data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
                logger.debug("Audio data loaded successfully.")

            # Process the audio data synchronously
            input_values = processor(torch.tensor(audio_data), return_tensors="pt", padding="longest").input_values
            with torch.no_grad():
                logits = model(input_values).logits
            predicted_ids = torch.argmax(logits, dim=-1)
            transcription = processor.batch_decode(predicted_ids)[0]
            logger.info("Transcription successful.")

            return JsonResponse({'status': 'Completed', 'transcription': transcription})

        except Exception as e:
            logger.error(f"Error processing audio file: {e}")
            return JsonResponse({'error': 'Audio processing failed'}, status=500)
    
    logger.warning("Invalid request received for speech-to-text.")
    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def text_to_speech(request):
    logger.info("Received request for text-to-speech.")
    if request.method == 'POST':
        text = request.POST.get('text')
        language = request.POST.get('language', 'en')
        tld = request.POST.get('tld', 'us')

        logger.debug(f"Language: {language}, TLD: {tld}, Text: {text}")

        if text:
            try:
                # Validate language code
                if language not in tts_langs():
                    logger.warning(f"Invalid language code: {language}")
                    return JsonResponse({'error': 'Invalid language code'}, status=400)
                
                # Generate audio using gTTS
                tts = gTTS(text=text, lang=language, tld=tld)
                audio_file = io.BytesIO()
                tts.write_to_fp(audio_file)
                audio_file.seek(0)  # Reset file pointer to the beginning

                # Log the success of TTS generation
                logger.info("Text-to-speech generation successful.")

                # Return the audio as an HTTP response
                response = HttpResponse(audio_file, content_type="audio/mpeg")
                response['Content-Disposition'] = 'inline; filename="output.mp3"'
                response['Content-Length'] = audio_file.getbuffer().nbytes  # Set content length for streaming
                return response

            except ValueError:
                logger.error("Invalid language code provided for text-to-speech.")
                return JsonResponse({'error': 'Invalid language code'}, status=400)

    logger.warning("Invalid request received for text-to-speech.")
    return JsonResponse({'error': 'Invalid request'}, status=400)
