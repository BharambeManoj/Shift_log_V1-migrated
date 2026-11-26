import React from 'react';
import { BellRing, X, Eye, Clock, CheckCircle2 } from 'lucide-react';

const SHIFT_LABELS = {
  first: 'First Shift (A)',
  second: 'Second Shift (B)',
  third: 'Third Shift (C)',
};

export function HandoverNotificationPopup({
  notifications = [],
  onReview,
  onDismiss,
  onDismissAll,
  notificationPermission,
  onRequestBrowserPermission,
}) {
  if (!notifications || notifications.length === 0) return null;

  const latest = notifications[0];
  const extraCount = notifications.length - 1;
  const shiftLabel = SHIFT_LABELS[latest.shift_type] || latest.shift_type;

  return (
    <div
      role="alert"
      aria-live="assertive"
      className="fixed bottom-4 right-4 z-50 w-[calc(100vw-2rem)] max-w-sm bg-white border border-amber-300 rounded-xl shadow-2xl overflow-hidden animate-in fade-in slide-in-from-bottom-4 duration-200"
    >
      {/* Bosch amber/orange top accent bar */}
      <div className="h-1.5 w-full bg-gradient-to-r from-amber-500 via-orange-500 to-red-600" />

      <div className="p-4">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2">
            <div className="p-1.5 rounded-lg bg-amber-100 text-amber-700 flex-shrink-0">
              <BellRing className="w-4 h-4 animate-pulse" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-app-text uppercase tracking-wide">
                Shift Handover For You
              </h4>
              <p className="text-[11px] text-app-muted">
                {latest.log_id} {extraCount > 0 ? `(+${extraCount} more pending)` : ''}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onDismiss(latest.id)}
            className="p-1 text-app-muted hover:text-app-text rounded-md transition-colors"
            aria-label="Dismiss notification"
            title="Dismiss"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="mt-2.5 text-xs text-app-text leading-relaxed">
          <span className="font-semibold text-primary">{latest.supervisor_name}</span> submitted a shift log for your acknowledgement.
        </div>

        <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-app-muted">
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-gray-100 font-medium text-app-text">
            <Clock className="w-3 h-3 text-amber-600" />
            {shiftLabel} • {latest.shift_date}
          </span>
          {latest.sub_department_name && (
            <span className="px-2 py-0.5 rounded bg-green-50 text-primary font-medium truncate max-w-[180px]">
              {latest.sub_department_name}
            </span>
          )}
        </div>

        <div className="mt-3.5 flex items-center justify-between gap-2 pt-2.5 border-t border-app-border">
          <button
            type="button"
            onClick={() => onReview(latest.id)}
            className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary hover:bg-green-800 text-white text-xs font-semibold transition-colors shadow-sm"
          >
            <Eye className="w-3.5 h-3.5" />
            <span>Review &amp; Acknowledge</span>
          </button>

          {extraCount > 0 ? (
            <button
              type="button"
              onClick={onDismissAll}
              title="Remind me again in 5 minutes"
              className="px-2.5 py-1.5 rounded-lg border border-app-border text-xs font-medium text-app-muted hover:text-app-text hover:bg-gray-50 transition-colors"
            >
              Snooze 5m
            </button>
          ) : (
            <button
              type="button"
              onClick={() => onDismiss(latest.id)}
              title="Remind me again in 5 minutes"
              className="px-2.5 py-1.5 rounded-lg border border-app-border text-xs font-medium text-app-muted hover:text-app-text hover:bg-gray-50 transition-colors"
            >
              Later (5m)
            </button>
          )}
        </div>

        {notificationPermission === 'default' && (
          <button
            type="button"
            onClick={onRequestBrowserPermission}
            className="mt-2.5 w-full flex items-center justify-center gap-1.5 py-1 text-[11px] font-medium text-amber-700 hover:text-amber-800 bg-amber-50 hover:bg-amber-100 rounded-md transition-colors"
          >
            <CheckCircle2 className="w-3 h-3" />
            <span>Enable desktop alerts when PWA is minimized</span>
          </button>
        )}
      </div>
    </div>
  );
}
