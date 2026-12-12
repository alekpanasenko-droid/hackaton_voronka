import React from 'react';

export function Button({ children, className = '', ...props }) {
  return <button type="button" className={`pilot-button ${className}`} {...props}>{children}</button>;
}

export function BrandMark() {
  return <span className="pilot-mark" aria-hidden="true"><i /><i /><i /></span>;
}
