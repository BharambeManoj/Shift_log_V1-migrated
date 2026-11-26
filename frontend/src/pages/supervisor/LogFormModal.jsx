import React, { useState, useEffect, useMemo } from 'react';
import { Modal } from '../../components/common/Modal';
import { Button } from '../../components/common/Button';
import { api } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import {
  AlertCircle,
  CheckCircle2,
  Plus,
  Trash2,
  Target,
  Clock,
  Building2,
  Calendar,
} from 'lucide-react';

const getTodayDateString = () => {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
};

const parseReasons = (rawReason) => {
  if (!rawReason || typeof rawReason !== 'string') {
    return { reason_1: '', reason_2: '', reason_3: '' };
  }
  const lines = rawReason
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  const numbered = lines.filter((line) => /^[123]\.\s*/.test(line));
  if (numbered.length > 0) {
    const cleaned = lines.map((line) => line.replace(/^[123]\.\s*/, '').trim());
    return {
      reason_1: cleaned[0] || '',
      reason_2: cleaned[1] || '',
      reason_3: cleaned[2] || '',
    };
  }
  return { reason_1: rawReason.trim(), reason_2: '', reason_3: '' };
};

const formatReasons = (k) => {
  const parts = [k.reason_1, k.reason_2, k.reason_3]
    .map((r) => (r || '').trim())
    .filter(Boolean);
  return parts.map((r, idx) => `${idx + 1}. ${r}`).join('\n');
};

const createEmptyKpi = () => ({
  kpi_name: '',
  target_value: '',
  actual_value: '',
  measurement_direction: 'higher_is_better',
  reason_1: '',
  reason_2: '',
  reason_3: '',
  corrective_action: '',
  responsible_person: '',
  target_completion_date: getTodayDateString(),
});

// Live outcome calculation helper
export const calculateOutcome = (direction, target, actual) => {
  if (target === '' || actual === '' || target == null || actual == null) {
    return 'pending';
  }
  const t = Number(target);
  const a = Number(actual);
  if (isNaN(t) || isNaN(a)) return 'pending';

  if (direction === 'lower_is_better') {
    return a <= t ? 'achieved' : 'not_achieved';
  }
  return a >= t ? 'achieved' : 'not_achieved';
};

export function LogFormModal({
  isOpen,
  onClose,
  onSuccess,
  editLog = null,
  assignedDeptId = null,
}) {
  const { user, isAdmin } = useAuth();
  const isEditing = !!editLog;

  const getTodayDate = () => {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  const [subDepartments, setSubDepartments] = useState([]);
  const [subDepartmentId, setSubDepartmentId] = useState('');
  const [shifts, setShifts] = useState([]);
  const [shiftDate, setShiftDate] = useState(getTodayDate());
  const [shiftType, setShiftType] = useState('first');
  const [briefingSummary, setBriefingSummary] = useState('');

  // Dynamic list of KPIs inside this single shift log
  const [kpis, setKpis] = useState([createEmptyKpi()]);

  // Track already-logged shifts for the selected date & sub-department
  const [existingShiftsForDate, setExistingShiftsForDate] = useState({});

  // Supervisors for Acknowledge To
  const [departmentSupervisors, setDepartmentSupervisors] = useState([]);
  const [acknowledgeToSupervisorId, setAcknowledgeToSupervisorId] = useState('');

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  // Fetch Sub-departments accessible to this user
  useEffect(() => {
    Promise.all([
      api.getMySubDepartments().catch(() => api.getSubDepartments()),
      api.getShifts().catch(() => [
        { shift_name: 'First Shift', shift_code: 'A' },
        { shift_name: 'Second Shift', shift_code: 'B' },
        { shift_name: 'Third Shift', shift_code: 'C' },
      ]),
    ]).then(([subs, shiftList]) => {
      const allSubs = subs || [];
      setSubDepartments(allSubs);
      setShifts(shiftList || []);
      const targetMainId = assignedDeptId || user?.main_department_id;
      const scopedSubs = !isAdmin && targetMainId
        ? allSubs.filter((s) => Number(s.main_department_id) === Number(targetMainId))
        : allSubs;
      if (!subDepartmentId && scopedSubs.length > 0) {
        setSubDepartmentId(String(scopedSubs[0].id));
      }
    });
  }, [isOpen, isAdmin, assignedDeptId, user?.main_department_id]);

  // Filter sub-departments strictly to user's assigned main department
  const filteredSubDepartments = useMemo(() => {
    const targetMainId = assignedDeptId || user?.main_department_id;
    if (!isAdmin && targetMainId) {
      return subDepartments.filter((s) => Number(s.main_department_id) === Number(targetMainId));
    }
    return subDepartments;
  }, [subDepartments, isAdmin, assignedDeptId, user?.main_department_id]);

  // Resolve read-only Main Department name for display
  const selectedSubDept = subDepartments.find((s) => String(s.id) === String(subDepartmentId));
  const displayMainDepartmentName =
    editLog?.main_department_name ||
    selectedSubDept?.main_department_name ||
    user?.main_department_name ||
    user?.department_name ||
    'Assigned Main Department';

  // Strip redundant main department prefix (e.g. "AS_INBOUND - General" -> "General")
  const formatSubDeptName = (sub) => {
    const rawName = (sub?.name || '').trim();
    const mainName = (sub?.main_department_name || displayMainDepartmentName || '').trim();
    if (!mainName) return rawName;
    const escaped = mainName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const stripped = rawName.replace(new RegExp(`^${escaped}\\s*[-–:|/]\\s*`, 'i'), '').trim();
    return stripped || rawName;
  };

  // Fetch supervisors when sub-department changes
  useEffect(() => {
    if (subDepartmentId) {
      // Find parent main department
      const currentSub = subDepartments.find((s) => String(s.id) === String(subDepartmentId));
      const targetDeptId = currentSub?.main_department_id || assignedDeptId || 1;
      api
        .getDepartmentSupervisors(targetDeptId)
        .then((sups) => setDepartmentSupervisors(sups))
        .catch(() => setDepartmentSupervisors([]));
    }
  }, [subDepartmentId, subDepartments, assignedDeptId]);

  // Check duplicate shifts for selected date
  useEffect(() => {
    if (!isOpen || isEditing || !subDepartmentId || !shiftDate) return;

    api
      .getShiftLogs({
        shift_date: shiftDate,
        page: 1,
        page_size: 10,
      })
      .then((res) => {
        const map = {};
        (res.items || []).forEach((item) => {
          if (String(item.sub_department_id || item.department_id) === String(subDepartmentId)) {
            map[item.shift_type] = item.log_id || `#${item.id}`;
          }
        });
        setExistingShiftsForDate(map);

        const order = ['first', 'second', 'third'];
        const available = order.find((s) => !map[s]);
        if (available && map[shiftType]) {
          setShiftType(available);
        }
      })
      .catch(() => {
        setExistingShiftsForDate({});
      });
  }, [isOpen, isEditing, subDepartmentId, shiftDate]);

  // Prefill when editing
  useEffect(() => {
    if (editLog) {
      setSubDepartmentId(String(editLog.sub_department_id || editLog.department_id || ''));
      setShiftDate(editLog.shift_date);
      setShiftType(editLog.shift_type);
      setBriefingSummary(editLog.briefing_summary || '');
      setAcknowledgeToSupervisorId(
        editLog.acknowledge_to_supervisor_id
          ? String(editLog.acknowledge_to_supervisor_id)
          : ''
      );

      const logKpis = editLog.kpis || editLog.tasks || [];
      if (Array.isArray(logKpis) && logKpis.length > 0) {
        setKpis(
          logKpis.map((k) => {
            const parsedReasons = parseReasons(k.reason_not_achieved);
            return {
              kpi_name: k.kpi_name || k.task_description || k.target_description || '',
              target_value: k.target_value != null ? String(k.target_value) : (k.target_description || ''),
              actual_value: k.actual_value != null ? String(k.actual_value) : '',
              measurement_direction: k.measurement_direction || 'higher_is_better',
              reason_1: parsedReasons.reason_1,
              reason_2: parsedReasons.reason_2,
              reason_3: parsedReasons.reason_3,
              corrective_action: k.corrective_action || k.next_shift_instructions || '',
              responsible_person: k.responsible_person || '',
              target_completion_date:
                k.target_completion_date && /^\d{4}-\d{2}-\d{2}$/.test(k.target_completion_date)
                  ? k.target_completion_date
                  : getTodayDateString(),
            };
          })
        );
      } else {
        setKpis([createEmptyKpi()]);
      }
    } else {
      setShiftDate(getTodayDate());
      setShiftType('first');
      setBriefingSummary('');
      setAcknowledgeToSupervisorId('');
      setKpis([createEmptyKpi()]);
    }
    setErrorMessage('');
  }, [editLog, isOpen]);

  const handleKpiChange = (index, field, value) => {
    setKpis((prev) =>
      prev.map((kpi, idx) => (idx === index ? { ...kpi, [field]: value } : kpi))
    );
  };

  const handleAddKpi = () => {
    setKpis((prev) => [...prev, createEmptyKpi()]);
  };

  const handleRemoveKpi = (index) => {
    if (kpis.length <= 1) return;
    setKpis((prev) => prev.filter((_, idx) => idx !== index));
  };

  const selectedShiftAlreadyExists =
    !isEditing && existingShiftsForDate[shiftType];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage('');

    if (selectedShiftAlreadyExists) {
      setErrorMessage(
        `A shift log for ${shiftType.toUpperCase()} Shift on ${shiftDate} already exists (${existingShiftsForDate[shiftType]}).`
      );
      return;
    }

    if (!subDepartmentId) {
      setErrorMessage('Please select a Sub-Department.');
      return;
    }

    // Filter out completely blank KPI rows; validate only if user entered partial failure fields
    const nonEmptyKpis = kpis.filter(
      (k) => k.kpi_name.trim() !== '' || k.target_value !== '' || k.actual_value !== ''
    );

    for (let i = 0; i < nonEmptyKpis.length; i++) {
      const k = nonEmptyKpis[i];
      if (k.target_value !== '' && isNaN(Number(k.target_value))) {
        setErrorMessage(`KPI #${i + 1}: Target must be a valid number.`);
        return;
      }
      if (k.actual_value !== '' && isNaN(Number(k.actual_value))) {
        setErrorMessage(`KPI #${i + 1}: Actual must be a valid number.`);
        return;
      }
    }

    const formattedKpis = nonEmptyKpis.map((k) => {
      const outcome = calculateOutcome(k.measurement_direction, k.target_value, k.actual_value);
      return {
        kpi_name: k.kpi_name.trim() || 'General KPI',
        target_value: k.target_value !== '' ? Number(k.target_value) : null,
        actual_value: k.actual_value !== '' ? Number(k.actual_value) : null,
        measurement_direction: k.measurement_direction || 'higher_is_better',
        reason_not_achieved: outcome === 'not_achieved' ? (formatReasons(k) || null) : null,
        corrective_action: outcome === 'not_achieved' ? (k.corrective_action.trim() || null) : null,
        responsible_person: outcome === 'not_achieved' ? (k.responsible_person.trim() || null) : null,
        target_completion_date: outcome === 'not_achieved' ? (k.target_completion_date.trim() || null) : null,
      };
    });

    setLoading(true);
    try {
      if (isEditing) {
        await api.updateShiftLog(editLog.id, {
          briefing_summary: briefingSummary.trim(),
          kpis: formattedKpis,
          acknowledge_to_supervisor_id: acknowledgeToSupervisorId ? Number(acknowledgeToSupervisorId) : undefined,
        });
      } else {
        await api.createShiftLog({
          sub_department_id: Number(subDepartmentId),
          shift_date: shiftDate,
          shift_type: shiftType,
          briefing_summary: briefingSummary.trim(),
          kpis: formattedKpis,
          acknowledge_to_supervisor_id: acknowledgeToSupervisorId ? Number(acknowledgeToSupervisorId) : undefined,
        });
      }

      onSuccess();
      onClose();
    } catch (err) {
      setErrorMessage(err.message || 'Failed to submit shift log. Please verify the inputs.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEditing ? 'Edit Shift Log & KPIs' : 'Register New Shift Log'}
      subtitle={
        isEditing
          ? `Modifying Log ${editLog.log_id || `#${editLog.id}`} — Update KPIs before acknowledgement`
          : 'Record shift operational performance, KPIs, and status'
      }
      maxWidth="max-w-5xl"
    >
      <form onSubmit={handleSubmit} className="space-y-5 text-xs">
        {errorMessage && (
          <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 text-status-error flex items-start space-x-2.5">
            <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
            <span>{errorMessage}</span>
          </div>
        )}

        {/* Read-Only Assigned Main Department Banner */}
        <div className="flex items-center justify-between px-3.5 py-2.5 rounded-lg bg-green-50 border border-green-200">
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 rounded-md bg-white border border-green-200 text-primary">
              <Building2 className="w-4 h-4" />
            </div>
            <div>
              <span className="block text-[10px] font-semibold uppercase tracking-wider text-primary">
                Assigned Main Department
              </span>
              <span className="block text-sm font-bold text-app-text">
                {displayMainDepartmentName}
              </span>
            </div>
          </div>
          <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-white text-app-muted border border-green-200">
            Read-Only
          </span>
        </div>

        {/* Top Grid: Sub-Department, Date, Shift */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Sub-Department <span className="text-red-500">*</span>
            </label>
            <select
              value={subDepartmentId}
              onChange={(e) => setSubDepartmentId(e.target.value)}
              disabled={isEditing}
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary disabled:bg-gray-100"
            >
              {filteredSubDepartments.map((s) => (
                <option key={s.id} value={s.id}>
                  {formatSubDeptName(s)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Shift Date <span className="text-red-500">*</span>
            </label>
            <input
              type="date"
              required
              disabled={isEditing}
              value={shiftDate}
              onChange={(e) => setShiftDate(e.target.value)}
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary disabled:bg-gray-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Shift <span className="text-red-500">*</span>
            </label>
            <select
              value={shiftType}
              onChange={(e) => setShiftType(e.target.value)}
              disabled={isEditing}
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary disabled:bg-gray-100"
            >
              <option value="first" disabled={!isEditing && !!existingShiftsForDate.first}>
                First Shift (A) (06:00 - 14:00)
                {!isEditing && existingShiftsForDate.first ? ' — Already Logged' : ''}
              </option>
              <option value="second" disabled={!isEditing && !!existingShiftsForDate.second}>
                Second Shift (B) (14:00 - 22:00)
                {!isEditing && existingShiftsForDate.second ? ' — Already Logged' : ''}
              </option>
              <option value="third" disabled={!isEditing && !!existingShiftsForDate.third}>
                Third Shift (C) (22:00 - 06:00)
                {!isEditing && existingShiftsForDate.third ? ' — Already Logged' : ''}
              </option>
            </select>
          </div>
        </div>

        {/* Acknowledge To Dropdown */}
        <div>
          <label className="block text-xs font-semibold text-app-text mb-1">
            Acknowledge To (Incoming Supervisor)
          </label>
          <select
            value={acknowledgeToSupervisorId}
            onChange={(e) => setAcknowledgeToSupervisorId(e.target.value)}
            className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">Designate incoming supervisor (optional)...</option>
            {departmentSupervisors.map((s) => (
              <option key={s.id} value={s.id}>
                {s.full_name} ({s.username})
              </option>
            ))}
          </select>
        </div>

        {/* Multiple KPI Section */}
        <div className="space-y-4">
          <div className="flex items-center justify-between border-b border-app-border pb-2">
            <div className="flex items-center space-x-2">
              <Target className="w-4 h-4 text-primary" />
              <span className="text-xs font-bold text-app-text uppercase tracking-wider">
                Recorded Shift KPIs ({kpis.length})
              </span>
            </div>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              icon={Plus}
              onClick={handleAddKpi}
            >
              Add KPI
            </Button>
          </div>

          {kpis.map((kpi, idx) => {
            const outcome = calculateOutcome(
              kpi.measurement_direction,
              kpi.target_value,
              kpi.actual_value
            );

            return (
              <div
                key={idx}
                className="p-4 rounded-xl border border-app-border bg-gray-50/70 space-y-3.5 relative"
              >
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-primary/10 text-primary border border-primary/20">
                    KPI #{idx + 1}
                  </span>
                  {kpis.length > 1 && (
                    <button
                      type="button"
                      onClick={() => handleRemoveKpi(idx)}
                      className="inline-flex items-center text-xs text-status-error hover:underline"
                    >
                      <Trash2 className="w-3.5 h-3.5 mr-1" />
                      Remove KPI
                    </button>
                  )}
                </div>

                {/* Primary KPI Fields: Name, Target, Actual, Direction */}
                <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
                  <div className="sm:col-span-1">
                    <label className="block text-xs font-semibold text-app-text mb-1">
                      KPI Name
                    </label>
                    <input
                      type="text"
                      value={kpi.kpi_name}
                      onChange={(e) => handleKpiChange(idx, 'kpi_name', e.target.value)}
                      placeholder="e.g. On-Time Dispatch"
                      className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-app-text mb-1">
                      Target
                    </label>
                    <input
                      type="number"
                      step="any"
                      value={kpi.target_value}
                      onChange={(e) => handleKpiChange(idx, 'target_value', e.target.value)}
                      placeholder="e.g. 98"
                      className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-app-text mb-1">
                      Actual
                    </label>
                    <input
                      type="number"
                      step="any"
                      value={kpi.actual_value}
                      onChange={(e) => handleKpiChange(idx, 'actual_value', e.target.value)}
                      placeholder="e.g. 95"
                      className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-app-text mb-1">
                      Measurement Direction
                    </label>
                    <select
                      value={kpi.measurement_direction}
                      onChange={(e) =>
                        handleKpiChange(idx, 'measurement_direction', e.target.value)
                      }
                      className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
                    >
                      <option value="higher_is_better">Higher Is Better (&ge; Target)</option>
                      <option value="lower_is_better">Lower Is Better (&le; Target)</option>
                    </select>
                  </div>
                </div>

                {/* Auto-calculated Final Status Badge */}
                <div className="flex items-center justify-between p-2.5 rounded-lg border bg-white">
                  <span className="font-semibold text-app-text">
                    KPI #{idx + 1} Calculated Status:
                  </span>
                  {outcome === 'achieved' ? (
                    <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-green-50 text-green-700 border border-green-300">
                      <CheckCircle2 className="w-3.5 h-3.5 mr-1.5 text-action" />
                      Achieved (Auto-Calculated)
                    </span>
                  ) : outcome === 'not_achieved' ? (
                    <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-orange-50 text-orange-700 border border-orange-300">
                      <AlertCircle className="w-3.5 h-3.5 mr-1.5 text-accent" />
                      Not Achieved (Auto-Calculated)
                    </span>
                  ) : (
                    <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-gray-50 text-gray-500 border border-gray-200">
                      Enter Target &amp; Actual values
                    </span>
                  )}
                </div>

                {/* Conditional Fields when Not Achieved */}
                {outcome === 'not_achieved' && (
                  <div className="p-3.5 rounded-xl bg-orange-50/70 border border-orange-200 space-y-3">
                    <div className="flex items-center space-x-1.5 text-xs font-bold text-accent">
                      <AlertCircle className="w-4 h-4" />
                      <span>KPI #{idx + 1} Non-Achievement Action Plan</span>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div className="space-y-2">
                        <label className="block text-xs font-semibold text-app-text">
                          Reasons for Not Achievement
                        </label>
                        <div>
                          <label className="block text-[11px] font-medium text-app-muted mb-0.5">
                            1st Reason
                          </label>
                          <input
                            type="text"
                            value={kpi.reason_1}
                            onChange={(e) =>
                              handleKpiChange(idx, 'reason_1', e.target.value)
                            }
                            placeholder="1. State primary root cause..."
                            className="block w-full px-3 py-1.5 text-xs rounded-lg border border-orange-300 bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-accent"
                          />
                        </div>
                        <div>
                          <label className="block text-[11px] font-medium text-app-muted mb-0.5">
                            2nd Reason
                          </label>
                          <input
                            type="text"
                            value={kpi.reason_2}
                            onChange={(e) =>
                              handleKpiChange(idx, 'reason_2', e.target.value)
                            }
                            placeholder="2. State secondary reason (optional)..."
                            className="block w-full px-3 py-1.5 text-xs rounded-lg border border-orange-300 bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-accent"
                          />
                        </div>
                        <div>
                          <label className="block text-[11px] font-medium text-app-muted mb-0.5">
                            3rd Reason
                          </label>
                          <input
                            type="text"
                            value={kpi.reason_3}
                            onChange={(e) =>
                              handleKpiChange(idx, 'reason_3', e.target.value)
                            }
                            placeholder="3. State third reason (optional)..."
                            className="block w-full px-3 py-1.5 text-xs rounded-lg border border-orange-300 bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-accent"
                          />
                        </div>
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-app-text mb-1">
                          Corrective Action
                        </label>
                        <textarea
                          rows={2}
                          value={kpi.corrective_action}
                          onChange={(e) =>
                            handleKpiChange(idx, 'corrective_action', e.target.value)
                          }
                          placeholder="Immediate resolution and prevention measure..."
                          className="block w-full px-3 py-2 text-xs rounded-lg border border-orange-300 bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-accent"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs font-semibold text-app-text mb-1">
                          Responsible Person
                        </label>
                        <input
                          type="text"
                          value={kpi.responsible_person}
                          onChange={(e) =>
                            handleKpiChange(idx, 'responsible_person', e.target.value)
                          }
                          placeholder="Name of owner/operator"
                          className="block w-full px-3 py-2 text-xs rounded-lg border border-orange-300 bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-accent"
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-app-text mb-1">
                          Target Completion Date
                        </label>
                        <input
                          type="date"
                          value={kpi.target_completion_date}
                          onChange={(e) =>
                            handleKpiChange(idx, 'target_completion_date', e.target.value)
                          }
                          className="block w-full px-3 py-2 text-xs rounded-lg border border-orange-300 bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-accent"
                        />
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Overall Shift Briefing Summary */}
        <div>
          <label className="block text-xs font-semibold text-app-text mb-1">
            Overall Shift Briefing / Summary
          </label>
          <textarea
            rows={2}
            value={briefingSummary}
            onChange={(e) => setBriefingSummary(e.target.value)}
            placeholder="Summary of overall shift operational conditions, safety briefing, and equipment status..."
            className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
          />
        </div>

        {/* Modal Actions */}
        <div className="flex items-center justify-end space-x-3 pt-4 border-t border-app-border">
          <Button
            type="button"
            variant="secondary"
            size="md"
            onClick={onClose}
            disabled={loading}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            variant="primary"
            size="md"
            loading={loading}
            disabled={!!selectedShiftAlreadyExists}
          >
            {isEditing
              ? `Save Changes (${kpis.length} KPI${kpis.length > 1 ? 's' : ''})`
              : `Submit Shift Log (${kpis.length} KPI${kpis.length > 1 ? 's' : ''})`}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
