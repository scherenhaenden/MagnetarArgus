import { Routes } from '@angular/router';

import { LoginPageComponent } from './login-page.component';
import { WorkspacePageComponent } from './workspace-page.component';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'login' },
  { path: 'login', component: LoginPageComponent },
  { path: 'portfolio', component: WorkspacePageComponent, data: { mode: 'portfolio' } },
  { path: 'discover', component: WorkspacePageComponent, data: { mode: 'discover' } },
  { path: '**', redirectTo: 'login' },
];
