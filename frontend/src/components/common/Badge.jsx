import React from 'react';

export function OutcomeBadge({ outcome }) {
  if (outcome === 'achieved') {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-green-100 text-primary border border-green-200">
        <span className="w-1.5 h-1.5 rounded-full bg-action mr-1.5"></span>
        Target Achieved
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-orange-100 text-accent border border-orange-200">
      <span className="w-1.5 h-1.5 rounded-full bg-accent mr-1.5"></span>
      Not Achieved
    </span>
  );
}

export function HandoverBadge({ status }) {
  if (status === 'pending') {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 border border-amber-200">
        Pending Handover
      </span>
    );
  }
  if (status === 'acknowledged') {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 text-blue-800 border border-blue-200">
        Acknowledged
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-600 border border-gray-200">
      None
    </span>
  );
}

export function ShiftBadge({ shift }) {
  const styles = {
    first: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    second: 'bg-indigo-50 text-indigo-800 border-indigo-200',
    third: 'bg-purple-50 text-purple-800 border-purple-200',
  };
  const labels = {
    first: 'First Shift (A)',
    second: 'Second Shift (B)',
    third: 'Third Shift (C)',
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-medium border ${styles[shift] || 'bg-gray-50 text-gray-700'}`}>
      {labels[shift] || shift}
    </span>
  );
}

export function RoleBadge({ role, isActive = true }) {
  if (!isActive) {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-red-100 text-red-700">
        Deactivated
      </span>
    );
  }
  if (role === 'admin') {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-purple-100 text-purple-800 border border-purple-200">
        Administrator
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-primary border border-green-200">
      Supervisor
    </span>
  );
}
