import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';
import { Sidebar } from './Sidebar';
import { HandoverNotificationPopup } from './HandoverNotificationPopup';
import { LogDetailModal } from '../../pages/supervisor/LogDetailModal';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';

export function AppLayout() {
  const { user, isAdmin } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isCollapsed, setIsCollapsed] = useState(() => {
    try {
      return localStorage.getItem('shiftlog_sidebar_collapsed') === 'true';
    } catch {
      return false;
    }
  });

  const [pendingNotifications, setPendingNotifications] = useState([]);
  const [snoozedUntil, setSnoozedUntil] = useState({});
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [reviewLog, setReviewLog] = useState(null);
  const [notificationPermission, setNotificationPermission] = useState(() =>
    typeof window !== 'undefined' && 'Notification' in window ? Notification.permission : 'unsupported'
  );
  const lastDesktopNotifiedRef = useRef(new Map());

  const REMINDER_INTERVAL_MS = 5 * 60 * 1000;

  const showPwaDesktopNotification = useCallback((item) => {
    if (typeof window === 'undefined' || !('Notification' in window)) return;
    if (Notification.permission !== 'granted') return;

    const title = `Shift Handover from ${item.supervisor_name}`;
    const body = `${item.log_id} (${item.shift_date}) is waiting for your acknowledgement.`;
    const base = import.meta.env.BASE_URL || '/shiftlogbook/';
    const options = {
      body,
      icon: `${base}boschtab_logo.png`,
      badge: `${base}boschtab_logo.png`,
      tag: `shift-handover-${item.id}`,
      renotify: true,
    };

    try {
      if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
        navigator.serviceWorker.ready
          .then((reg) => reg.showNotification(title, options))
          .catch(() => new Notification(title, options));
      } else {
        new Notification(title, options);
      }
    } catch {
      // Ignore browser notification errors
    }
  }, []);

  const fetchPendingNotifications = useCallback(async () => {
    if (!user || isAdmin) {
      setPendingNotifications([]);
      return;
    }
    try {
      const res = await api.getMyPendingNotifications();
      const items = Array.isArray(res?.items) ? res.items : [];
      const currentNow = Date.now();
      setNowMs(currentNow);
      setPendingNotifications(items);

      // Fire desktop/PWA notification immediately and every 5 minutes while unacknowledged
      items.forEach((item) => {
        const lastNotified = lastDesktopNotifiedRef.current.get(item.id) || 0;
        if (currentNow - lastNotified >= REMINDER_INTERVAL_MS) {
          lastDesktopNotifiedRef.current.set(item.id, currentNow);
          if (document.hidden) {
            showPwaDesktopNotification(item);
          }
        }
      });
    } catch {
      // Silently ignore polling errors
    }
  }, [user, isAdmin, showPwaDesktopNotification, REMINDER_INTERVAL_MS]);

  useEffect(() => {
    fetchPendingNotifications();
    if (!user || isAdmin) return undefined;

    const interval = setInterval(fetchPendingNotifications, 15000);
    const handleRefreshEvent = () => fetchPendingNotifications();
    window.addEventListener('shiftlog:refresh-notifications', handleRefreshEvent);

    return () => {
      clearInterval(interval);
      window.removeEventListener('shiftlog:refresh-notifications', handleRefreshEvent);
    };
  }, [user, isAdmin, fetchPendingNotifications]);

  const handleOpenPendingLog = async (logId) => {
    try {
      const fullLog = await api.getShiftLog(logId);
      setReviewLog(fullLog);
    } catch {
      // Ignore if log is no longer accessible
    }
  };

  const handleRequestBrowserPermission = async () => {
    if (typeof window === 'undefined' || !('Notification' in window)) return;
    try {
      const perm = await Notification.requestPermission();
      setNotificationPermission(perm);
    } catch {
      // Ignore permission prompt errors
    }
  };

  const visiblePopupNotifications = pendingNotifications.filter((item) => {
    const until = snoozedUntil[item.id];
    return !until || nowMs >= until;
  });

  const handleSnoozeNotification = (id) => {
    const until = Date.now() + REMINDER_INTERVAL_MS;
    setSnoozedUntil((prev) => ({ ...prev, [id]: until }));
  };

  const handleSnoozeAllNotifications = () => {
    const until = Date.now() + REMINDER_INTERVAL_MS;
    setSnoozedUntil((prev) => {
      const next = { ...prev };
      pendingNotifications.forEach((item) => {
        next[item.id] = until;
      });
      return next;
    });
  };

  const handleToggleCollapse = () => {
    setIsCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem('shiftlog_sidebar_collapsed', String(next));
      } catch {
        // Ignore storage errors
      }
      return next;
    });
  };

  return (
    <div className="min-h-screen bg-app-bg text-app-text flex flex-col pt-[60px]">
      <Navbar onToggleSidebar={() => setSidebarOpen((prev) => !prev)} />
      <div
        className={`flex-1 flex transition-all duration-200 ${
          isCollapsed ? 'md:pl-[72px]' : 'md:pl-64'
        }`}
      >
        <Sidebar
          isOpen={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          isCollapsed={isCollapsed}
          onToggleCollapse={handleToggleCollapse}
          pendingNotifications={pendingNotifications}
          onOpenPendingNotification={handleOpenPendingLog}
        />
        <main className="flex-1 p-4 sm:p-6 lg:p-8 w-full min-w-0 overflow-x-hidden">
          <div className="w-full max-w-[1600px] mx-auto">
            <Outlet />
          </div>
        </main>
      </div>

      {!isAdmin && (
        <HandoverNotificationPopup
          notifications={visiblePopupNotifications}
          onReview={handleOpenPendingLog}
          onDismiss={handleSnoozeNotification}
          onDismissAll={handleSnoozeAllNotifications}
          notificationPermission={notificationPermission}
          onRequestBrowserPermission={handleRequestBrowserPermission}
        />
      )}

      {reviewLog && (
        <LogDetailModal
          isOpen={!!reviewLog}
          onClose={() => setReviewLog(null)}
          log={reviewLog}
          isAdmin={isAdmin}
          onAcknowledged={() => {
            setReviewLog(null);
            fetchPendingNotifications();
          }}
        />
      )}
    </div>
  );
}
