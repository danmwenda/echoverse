import { Component, OnInit } from '@angular/core';
import { ApiService } from './services/api.service';
import { CommonModule } from '@angular/common';
import { environment } from '../environments/environment';

declare global {
  interface Window {
    adsbygoogle: any[];
  }
}

declare var adsbygoogle: any[];
@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss'],
})
export class AppComponent implements OnInit {
  title = 'EchoVerse';
  audioUrl: string | null = null;
  transcribedText: string | null = null;
  isLoading = false;
  audioFile: File | null = null;
  currentView: 'textToSpeech' | 'speechToText' = 'textToSpeech';
  isAdBlocked = false;

  languages = [
    { name: 'English (Australia)', code: 'en' },
    { name: 'English (United Kingdom)', code: 'en' },
    { name: 'English (United States)', code: 'en' },
    { name: 'English (Canada)', code: 'en' },
    { name: 'English (India)', code: 'en' },
    { name: 'French (Canada)', code: 'fr' },
    { name: 'Mandarin (China Mainland)', code: 'zh-CN' },
    { name: 'Mandarin (Taiwan)', code: 'zh-TW' },
    { name: 'Portuguese (Brazil)', code: 'pt' },
    { name: 'Portuguese (Portugal)', code: 'pt' },
    { name: 'Spanish (Mexico)', code: 'es' },
    { name: 'Spanish (Spain)', code: 'es' },
    { name: 'Spanish (United States)', code: 'es' },
  ];

  tlds = [
    { name: 'English (Australia)', code: 'com.au' },
    { name: 'English (United Kingdom)', code: 'co.uk' },
    { name: 'United States (US)', code: 'us' },
    { name: 'Canada (CA)', code: 'ca' },
    { name: 'Ireland (IE)', code: 'ie' },
    { name: 'South Africa (ZA)', code: 'co.za' },
    { name: 'Nigeria (NG)', code: 'com.ng' },
    { name: 'France (FR)', code: 'fr' },
    { name: 'Any Domain', code: 'any' },
    { name: 'Brazil (BR)', code: 'com.br' },
    { name: 'Portugal (PT)', code: 'pt' },
    { name: 'Mexico (MX)', code: 'com.mx' },
  ];

  copied = false;
  errorMessage: string | null = null;
  successMessage: string | null = null;

  adsenseClientId = environment.ADSENSE_CLIENT_ID;
  adSlotIdSidebar = environment.AD_SLOT_ID_SIDEBAR;
  adSlotIdBottom = environment.AD_SLOT_ID_BOTTOM;

  location: Location;

  ngOnInit(): void {
    this.detectAdBlocker();
    setTimeout(() => {
      try {
        (window["adsbygoogle"] = window["adsbygoogle"] || []).push({});
        (window["adsbygoogle"] = window["adsbygoogle"] || []).push({});
      } catch (e) {
        console.error("ads", e);
      }
    }, 900);

  }

  private detectAdBlocker(): void {
    setTimeout(() => {
      const adTest = document.createElement('div');
      adTest.className = 'adsbygoogle-detect';
      adTest.style.display = 'none';
      document.body.appendChild(adTest);
      this.isAdBlocked = !adTest.offsetHeight;
      document.body.removeChild(adTest);
    }, 500); // Allow some time for the ad script to load
  }

  constructor(private apiService: ApiService) {
    this.location = window.location;
  }

  toggleView(view: 'textToSpeech' | 'speechToText') {
    this.resetStates();
    this.currentView = view;
  }

  private resetStates() {
    this.audioFile = null;
    this.transcribedText = null;
    this.audioUrl = null;
    this.errorMessage = null;
    this.successMessage = null;
    this.copied = false;
  }

  onTextToSpeech(
    text: string,
    language: string = 'en',
    tld: string = 'us'
  ): void {
    if (!text.trim()) {
      this.showError('Please provide text to convert.');
      return;
    }
    this.startLoading();
    this.apiService.textToSpeech(text, language, tld).subscribe(
      (audioBlob) => {
        this.audioUrl = URL.createObjectURL(audioBlob);
        this.showSuccess('Text successfully converted to speech!');
      },
      (error) => {
        console.error('Error during Text-to-Speech:', error);
        this.showError('Something went wrong. Please try again.');
      }
    );
  }

  onSpeechToText(event: any): void {
    this.audioFile = event.target.files[0];
    this.resetStates();
  }

  onSpeechToTextSubmit(): void {
    if (!this.audioFile) {
      this.showError('Please upload an audio file.');
      return;
    }
    this.startLoading();
    this.apiService.speechToText(this.audioFile).subscribe(
      (response) => {
        this.transcribedText = response.transcription;
        this.showSuccess('Speech successfully converted to text!');
      },
      (error) => {
        console.error('Error during Speech-to-Text:', error);
        this.showError('Something went wrong. Please try again.');
      }
    );
  }

  downloadAudio(): void {
    if (this.audioUrl) {
      const link = document.createElement('a');
      link.href = this.audioUrl;
      link.download = 'output.mp3';
      link.click();
    } else {
      this.showError('No audio file to download.');
    }
  }

  copyText(): void {
    if (this.transcribedText) {
      navigator.clipboard.writeText(this.transcribedText).then(
        () => this.showCopySuccess(),
        (error) => console.error('Failed to copy text: ', error)
      );
    }
  }

  private showSuccess(message: string) {
    this.successMessage = message;
    this.isLoading = false;
  }

  private showError(message: string) {
    this.errorMessage = message;
    this.isLoading = false;
  }

  private startLoading() {
    this.isLoading = true;
    this.errorMessage = null;
    this.successMessage = null;
  }

  private showCopySuccess() {
    this.copied = true;
    setTimeout(() => (this.copied = false), 2000);
  }
}
