import React from 'react';
import { Loader2 } from 'lucide-react';

export function Button({
  children,
  type = 'button',
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  onClick,
  className = '',
  icon: Icon,
  ...props
}) {
  const baseClasses = 'inline-flex items-center justify-center font-medium rounded-lg transition-colors duration-150 focus:outline-none focus:ring-2 focus:ring-offset-2';

  const variants = {
    primary: 'bg-primary text-white hover:bg-primary-hover focus:ring-primary disabled:bg-gray-300 disabled:text-gray-500',
    action: 'bg-action text-white hover:bg-action-hover focus:ring-action disabled:bg-gray-300 disabled:text-gray-500',
    secondary: 'bg-white text-app-text border border-app-border hover:bg-gray-50 focus:ring-primary disabled:bg-gray-100 disabled:text-gray-400',
    danger: 'bg-status-error text-white hover:bg-red-700 focus:ring-status-error disabled:bg-gray-300 disabled:text-gray-500',
    ghost: 'text-app-muted hover:text-app-text hover:bg-gray-100 focus:ring-primary',
  };

  const sizes = {
    sm: 'px-2.5 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-base',
  };

  return (
    <button
      type={type}
      disabled={disabled || loading}
      onClick={onClick}
      className={`${baseClasses} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {loading ? (
        <>
          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
          <span>Processing...</span>
        </>
      ) : (
        <>
          {Icon && <Icon className="w-4 h-4 mr-2 -ml-0.5" />}
          {children}
        </>
      )}
    </button>
  );
}
