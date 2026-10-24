import React from 'react';
import { RouterProvider } from 'react-router-dom';
import { router } from './router';
import { Providers } from './providers';
import { UrgentAlert } from '@/components/layout/UrgentAlert';

export const App: React.FC = () => {
  return (
    <Providers>
      {/* UrgentAlert mounted at app root, driven by emergencyStore, above all routes */}
      <UrgentAlert />
      <RouterProvider router={router} />
    </Providers>
  );
};

export default App;
