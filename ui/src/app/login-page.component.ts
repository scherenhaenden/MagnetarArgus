import { CommonModule } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

@Component({
  selector: 'app-login-page',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './login-page.component.html',
  styleUrl: './login-page.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LoginPageComponent {
  private readonly router = inject(Router);

  readonly apiBaseUrl = signal(localStorage.getItem('magnetar-api-base') || 'http://127.0.0.1:8000');
  readonly username = signal(localStorage.getItem('magnetar-username') || 'demo');
  readonly password = signal(localStorage.getItem('magnetar-password') || 'demo12345');
  readonly email = signal(
    localStorage.getItem('magnetar-email') ||
      `${localStorage.getItem('magnetar-username') || 'demo'}@example.com`,
  );
  readonly status = signal('Use your local FastAPI operator account or bootstrap a new one.');
  readonly error = signal('');
  readonly loading = signal(false);

  async login(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    this.status.set('Authenticating against FastAPI...');
    try {
      const body = new URLSearchParams({
        username: this.username().trim(),
        password: this.password(),
      });
      const response = await fetch(`${this.normalizedBaseUrl()}/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body,
      });
      const data = (await response.json().catch(() => ({}))) as { access_token?: string; detail?: string };
      if (!response.ok || !data.access_token) {
        throw new Error(data.detail || `Login failed with status ${response.status}`);
      }

      localStorage.setItem('magnetar-api-base', this.normalizedBaseUrl());
      localStorage.setItem('magnetar-token', data.access_token);
      localStorage.setItem('magnetar-username', this.username().trim());
      localStorage.setItem('magnetar-password', this.password());
      localStorage.setItem('magnetar-email', this.email().trim());
      this.status.set(`Authenticated as ${this.username().trim()}. Redirecting to portfolio...`);
      await this.router.navigateByUrl('/portfolio');
    } catch (error) {
      this.error.set(error instanceof Error ? error.message : 'Unknown login error.');
      this.status.set('Authentication failed.');
    } finally {
      this.loading.set(false);
    }
  }

  async createUser(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    this.status.set('Creating local operator account...');
    try {
      const response = await fetch(`${this.normalizedBaseUrl()}/users/bootstrap`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: this.username().trim(),
          email: this.email().trim(),
          password: this.password(),
        }),
      });
      const data = (await response.json().catch(() => ({}))) as { detail?: string };
      if (!response.ok) {
        throw new Error(data.detail || `User creation failed with status ${response.status}`);
      }

      this.status.set(`User ${this.username().trim()} created. Logging in...`);
      await this.login();
    } catch (error) {
      this.error.set(error instanceof Error ? error.message : 'Unknown bootstrap error.');
      this.status.set('User creation failed.');
      this.loading.set(false);
    }
  }

  private normalizedBaseUrl(): string {
    return this.apiBaseUrl().trim().replace(/\/$/, '');
  }
}
