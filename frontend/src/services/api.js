/**
 * Centralized API Client
 *
 * Enforces:
 * 1. credentials: 'include' on all requests for HttpOnly session cookies.
 * 2. Standardized error extraction (never swallows errors).
 * 3. Consistent Content-Type and X-Requested-With headers.
 * 4. Zero sensitive tokens in localStorage or sessionStorage.
 */

class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

const BASE_URL = (import.meta.env.BASE_URL || '/shiftlogbook/').replace(/\/+$/, '');
const buildUrl = (endpoint) => {
  if (!endpoint) return BASE_URL || '/';
  if (/^https?:\/\//i.test(endpoint)) return endpoint;
  if (BASE_URL && (endpoint === BASE_URL || endpoint.startsWith(`${BASE_URL}/`))) {
    return endpoint;
  }
  const normalized = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  return `${BASE_URL}${normalized}`;
};

  // Loads /shiftlogbook/bosch-logo.svg and converts it to a high-DPI PNG data URL for Outlook inline CID embedding
let cachedBoschLogoPng = null;
const getBoschLogoPngBase64 = () => {
  if (cachedBoschLogoPng) return Promise.resolve(cachedBoschLogoPng);
  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => {
      try {
        const naturalW = img.naturalWidth || img.width || 320;
        const naturalH = img.naturalHeight || img.height || 80;
        const scale = 2;
        const canvas = document.createElement('canvas');
        canvas.width = naturalW * scale;
        canvas.height = naturalH * scale;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        cachedBoschLogoPng = canvas.toDataURL('image/png');
        resolve(cachedBoschLogoPng);
      } catch {
        resolve(null);
      }
    };
    img.onerror = () => resolve(null);
    img.src = buildUrl('/bosch-logo.svg');
  });
};

// --- Industrial Serial Number (ISN) Formatter (Option A: [DEPT]-[YYMMDD]-[SHIFT][ID]) ---
const formatLogId = (log) => {
  if (!log) {
    return log;
  }
  if (log.log_id) {
    return log;
  }
  if (!log.id || !log.department_code || !log.shift_date || !log.shift_type) {
    return log;
  }
  const rawDate = log.shift_date.replace(/-/g, '');
  const datePart = rawDate.length === 8 ? rawDate.slice(2) : rawDate;
  const shiftInitial = log.shift_type.charAt(0).toUpperCase();
  const log_id = `${log.department_code.toUpperCase()}-${datePart}-${shiftInitial}${log.id}`;
  return { ...log, log_id };
};

async function request(endpoint, options = {}) {
  const defaultHeaders = {
    'Accept': 'application/json',
    'X-Requested-With': 'XMLHttpRequest',
  };

  if (options.body && !(options.body instanceof FormData)) {
    defaultHeaders['Content-Type'] = 'application/json';
  }

  const config = {
    ...options,
    credentials: 'include',
    headers: { ...defaultHeaders, ...options.headers },
  };

  let response;
  try {
    response = await fetch(buildUrl(endpoint), config);
  } catch (networkErr) {
    throw new ApiError('Unable to connect to the server. Please verify network connectivity.', 0, null);
  }

  let data = null;
  if (response.headers.get('content-type')?.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    let errorMsg = data?.detail || data?.error || 'An unexpected error occurred.';
    throw new ApiError(errorMsg, response.status, data);
  }

  // --- INTERCEPT AND FORMAT SHIFT LOG RESPONSES ---
  if (endpoint.startsWith('/api/shift-logs')) {
    if (data && Array.isArray(data.items)) {
      data.items = data.items.map(formatLogId);
    } else if (data && Array.isArray(data)) {
      data = data.map(formatLogId);
    } else if (data && data.id) {
      data = formatLogId(data);
    }
  }

  return data;
}

export const api = {
  // Auth
  login: (credentials) => request('/api/auth/login', { method: 'POST', body: JSON.stringify(credentials) }),
  logout: () => request('/api/auth/logout', { method: 'POST' }),
  getCurrentUser: () => request('/api/auth/me'),

  // Departments & Hierarchy
  getDepartments: () => request('/api/departments'),
  getDepartmentSupervisors: (deptId) => request(`/api/departments/${deptId}/supervisors`),
  getMainDepartments: () => request('/api/departments/main-departments'),
  getSubDepartments: (mainDeptId) => request(`/api/departments/sub-departments${mainDeptId ? `?main_department_id=${mainDeptId}` : ''}`),
  getMySubDepartments: () => request('/api/departments/my-sub-departments'),

  // Shifts
  getShifts: () => request('/api/shifts'),

  // Shift Logs
  getTodayShifts: (params = {}) => {
    const query = new URLSearchParams(Object.entries(params).filter(([, val]) => val != null && val !== ''));
    return request(`/api/shift-logs/today?${query.toString()}`);
  },
  getShiftLogs: (params = {}) => {
    const query = new URLSearchParams(Object.entries(params).filter(([, val]) => val != null && val !== ''));
    return request(`/api/shift-logs?${query.toString()}`);
  },
  getShiftLog: (id) => request(`/api/shift-logs/${id}`),
  createShiftLog: (payload) => request('/api/shift-logs', { method: 'POST', body: JSON.stringify(payload) }),
  updateShiftLog: (id, payload) => request(`/api/shift-logs/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  getPendingHandovers: (deptId) => request(`/api/shift-logs/pending-handover?department_id=${deptId}`),
  getMyPendingNotifications: () => request('/api/shift-logs/my-pending-notifications'),
  acknowledgeHandover: (sourceId, payload) => request(`/api/shift-logs/${sourceId}/acknowledge`, { method: 'POST', body: JSON.stringify(payload) }),
  downloadShiftLogEml: async (id) => {
    const logoPngBase64 = await getBoschLogoPngBase64();
    const res = await fetch(buildUrl(`/api/shift-logs/${id}/email-eml`), {
      method: 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
      },
      body: JSON.stringify({ logo_png_base64: logoPngBase64 }),
    });

    if (!res.ok) {
      let errMsg = `Failed to generate EML file (HTTP ${res.status}).`;
      try {
        const errData = await res.json();
        errMsg = errData.detail || errData.error || errMsg;
      } catch {
        // Non-JSON error response
      }
      throw new ApiError(errMsg, res.status, null);
    }

    const disposition = res.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="?([^"]+)"?/i);
    const filename = (match && match[1]) ? match[1] : `ShiftLog_${id}.eml`;

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    try {
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } finally {
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    return { downloaded: true, filename };
  },

  // Admin
  getDashboardStats: () => request('/api/admin/dashboard-stats'),
  getSupervisors: () => request('/api/admin/supervisors'),
  createSupervisor: (payload) => request('/api/admin/supervisors', { method: 'POST', body: JSON.stringify(payload) }),
  setSupervisorStatus: (id, isActive) => request(`/api/admin/supervisors/${id}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: isActive }) }),
  resetSupervisorPassword: (id, newPassword) => request(`/api/admin/supervisors/${id}/reset-password`, { method: 'POST', body: JSON.stringify({ new_password: newPassword }) }),
  deleteSupervisor: (id) => request(`/api/admin/supervisors/${id}`, { method: 'DELETE' }),

  getAdmins: () => request('/api/admin/admins'),
  createAdmin: (payload) => request('/api/admin/admins', { method: 'POST', body: JSON.stringify(payload) }),
  setAdminStatus: (id, isActive) => request(`/api/admin/admins/${id}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: isActive }) }),
  resetAdminPassword: (id, newPassword) => request(`/api/admin/admins/${id}/reset-password`, { method: 'POST', body: JSON.stringify({ new_password: newPassword }) }),
  deleteAdmin: (id) => request(`/api/admin/admins/${id}`, { method: 'DELETE' }),

  getAllMainDepartments: (params = {}) => {
    const query = new URLSearchParams(Object.entries(params).filter(([, val]) => val != null && val !== ''));
    return request(`/api/admin/main-departments?${query.toString()}`);
  },
  createMainDepartment: (payload) => request('/api/admin/main-departments', { method: 'POST', body: JSON.stringify(payload) }),
  updateMainDepartment: (id, payload) => request(`/api/admin/main-departments/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  setMainDepartmentStatus: (id, isActive) => request(`/api/admin/main-departments/${id}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: isActive }) }),
  deleteMainDepartment: (id) => request(`/api/admin/main-departments/${id}`, { method: 'DELETE' }),

  getAllSubDepartments: (params = {}) => {
    const query = new URLSearchParams(Object.entries(params).filter(([, val]) => val != null && val !== ''));
    return request(`/api/admin/sub-departments?${query.toString()}`);
  },
  createSubDepartment: (payload) => request('/api/admin/sub-departments', { method: 'POST', body: JSON.stringify(payload) }),
  updateSubDepartment: (id, payload) => request(`/api/admin/sub-departments/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  setSubDepartmentStatus: (id, isActive) => request(`/api/admin/sub-departments/${id}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: isActive }) }),
  deleteSubDepartment: (id) => request(`/api/admin/sub-departments/${id}`, { method: 'DELETE' }),

  getAllShifts: () => request('/api/admin/shifts'),
  createShift: (payload) => request('/api/admin/shifts', { method: 'POST', body: JSON.stringify(payload) }),
  updateShift: (id, payload) => request(`/api/admin/shifts/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  setShiftStatus: (id, isActive) => request(`/api/admin/shifts/${id}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: isActive }) }),
  deleteShift: (id) => request(`/api/admin/shifts/${id}`, { method: 'DELETE' }),

  addAdminComment: (logId, text) => request(`/api/admin/shift-logs/${logId}/comments`, { method: 'POST', body: JSON.stringify({ comment_text: text }) }),
  getAuditLogs: (params = {}) => {
    const query = new URLSearchParams(Object.entries(params).filter(([, val]) => val != null && val !== ''));
    return request(`/api/admin/audit-logs?${query.toString()}`);
  },
};
