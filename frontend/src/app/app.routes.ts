import { Routes } from '@angular/router';

import { ClaimMatcher } from './pages/claim-matcher/claim-matcher';

export const routes: Routes = [
  {
    path: '',
    component: ClaimMatcher,
  },
  {
    path: '**',
    redirectTo: '',
  },
];
