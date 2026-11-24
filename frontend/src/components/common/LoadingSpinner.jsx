import React from 'react';
import { Loader2 } from 'lucide-react';

export function LoadingSpinner({ message = 'Loading...', size = 'md' }) {
  const sizes = {
    sm: 'w-4 h-4',
    md: 'w-8 h-8',
    lg: 'w-12 h-12',
  };

  return (
    <div className="flex flex-col items-center justify-center py-12 px-4" role="status">
      <Loader2 className={`${sizes[size]} animate-spin text-primary mb-3`} />
      <span className="text-xs font-medium text-app-muted">{message}</span>
    </div>
  );
}
