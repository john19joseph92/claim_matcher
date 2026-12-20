import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter } from '@angular/router';
import { routes } from './app.routes';

import {
    withInterceptors, provideHttpClient
} from '@angular/common/http';
import { httpErrorInterceptor } from './core/interceptors/http-error.interceptor';

// import { provideHttpClient } from '@angular/common/http';
// import { provideAnimations } from '@angular/platform-browser/animations';


export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes),
    // provideHttpClient()
    // provideAnimations()
    provideHttpClient(
      withInterceptors([httpErrorInterceptor]) // Register interceptor
    )
  ]
};
