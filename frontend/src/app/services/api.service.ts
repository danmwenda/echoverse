import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

@Injectable({
  providedIn: 'root',
})
export class ApiService {
  private apiUrl = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // Send text for TTS (Text to Speech) conversion
  textToSpeech(text: string, language: string = 'en', tld: string = 'us'): Observable<Blob> {
    const body = { text, language, tld };
    return this.http.post(`${this.apiUrl}/text-to-speech/`, body, {
      responseType: 'blob', // Expecting audio in response
    });
  }

  // Send audio file for STT (Speech to Text) conversion
  speechToText(audioFile: File): Observable<any> {
    const formData = new FormData();
    formData.append('audio', audioFile, audioFile.name);

    return this.http.post(`${this.apiUrl}/speech-to-text/`, formData);
  }
}
