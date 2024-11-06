import { Component } from '@angular/core';
import { ApiService } from './services/api.service'; // Adjust the path if needed
import { CommonModule } from '@angular/common'; // Import CommonModule

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule], // Only need CommonModule now, no need for HttpClientModule here
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss']
})
export class AppComponent {
  title = 'EchoVerse';
  audioUrl: string | null = null;
  transcribedText: string | null = null;

  constructor(private apiService: ApiService) {}

  // Text to Speech
  onTextToSpeech(text: string, language: string = 'en', tld: string = 'us'): void {
    this.apiService.textToSpeech(text, language, tld).subscribe(
      (audioBlob) => {
        this.audioUrl = URL.createObjectURL(audioBlob);
      },
      (error) => {
        console.error('Error during Text-to-Speech:', error);
      }
    );
  }

  // Speech to Text
  onSpeechToText(event: any): void {
    const file = event.target.files[0];
    if (!file) return;

    this.apiService.speechToText(file).subscribe(
      (response) => {
        this.transcribedText = response.transcription;
      },
      (error) => {
        console.error('Error during Speech-to-Text:', error);
      }
    );
  }
}
