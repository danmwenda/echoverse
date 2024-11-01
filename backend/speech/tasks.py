from celery import shared_task
import torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

# Load models
model = Wav2Vec2ForCTC.from_pretrained("facebook/wav2vec2-large-960h")
processor = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-large-960h")

@shared_task
def process_speech_to_text(audio_data):
    input_values = processor(torch.tensor(audio_data), return_tensors="pt", padding="longest").input_values
    with torch.no_grad():
        logits = model(input_values).logits
    predicted_ids = torch.argmax(logits, dim=-1)
    return processor.batch_decode(predicted_ids)[0]
