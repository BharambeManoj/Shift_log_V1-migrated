import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { TodayShiftLogsSection } from '../../components/dashboard/TodayShiftLogsSection';
import {
  Layers,
  Building2,
  FolderTree,
  RefreshCw,
  RotateCcw,
  Calendar,
  X,
} from 'lucide-react';

export function TodayShiftsAdminPage() {
  const { user, isAdmin } = useAuth();

  // Locked strictly to Today's business date
  const getTodayDate = () => {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  const todayStr = useMemo(() => getTodayDate(), []);
  const todayFormatted = useMemo(() => {
    return new Date().toLocaleDateString(undefined, {
      weekday: 'short',
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });
  }, []);

  // Department Filters ONLY
  const [mainDeptFilter, setMainDeptFilter] = useState('');
  const [subDeptFilter, setSubDeptFilter] = useState('');

  // Dropdown Reference Data
  const [mainDepartments, setMainDepartments] = useState([]);
  const [subDepartments, setSubDepartments] = useState([]);
  const [loadingMeta, setLoadingMeta] = useState(true);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // Fetch Department Metadata on Mount
  useEffect(() => {
    setLoadingMeta(true);
    if (isAdmin) {
      Promise.all([
        api.getAllMainDepartments().catch(() => []),
        api.getAllSubDepartments().catch(() => []),
      ])
        .then(([mains, subs]) => {
          setMainDepartments(Array.isArray(mains) ? mains : []);
          setSubDepartments(Array.isArray(subs) ? subs : []);
        })
        .finally(() => setLoadingMeta(false));
    } else {
      const deptId = user?.main_department_id || user?.department_id;
      Promise.all([
        api.getMainDepartments().catch(() => []),
        api.getSubDepartments(deptId).catch(() => []),
      ])
        .then(([mains, subs]) => {
          setMainDepartments(Array.isArray(mains) ? mains : []);
          setSubDepartments(Array.isArray(subs) ? subs : []);
          if (deptId) setMainDeptFilter(String(deptId));
        })
        .finally(() => setLoadingMeta(false));
    }
  }, [isAdmin, user]);

  // Cascading Sub-Departments based on selected Main Department
  const filteredSubDepartments = useMemo(() => {
    const list = Array.isArray(subDepartments) ? subDepartments : [];
    if (!mainDeptFilter) return list;
    const mainId = Number(mainDeptFilter);
    return list.filter((sub) => sub.main_department_id === mainId);
  }, [subDepartments, mainDeptFilter]);

  // Handle Main Dept change with automatic sub-dept reset if not matching
  const handleMainDeptChange = (e) => {
    const newMainId = e.target.value;
    setMainDeptFilter(newMainId);
    if (newMainId && subDeptFilter) {
      const list = Array.isArray(subDepartments) ? subDepartments : [];
      const match = list.find(
        (s) => s.id === Number(subDeptFilter) && s.main_department_id === Number(newMainId)
      );
      if (!match) setSubDeptFilter('');
    }
  };

  // Reset department filters
  const handleResetFilters = () => {
    if (isAdmin) {
      setMainDeptFilter('');
    }
    setSubDeptFilter('');
  };

  // Compile filter params: strictly today's date + department filters
  const activeFilterParams = useMemo(() => {
    const params = {
      shift_date: todayStr,
    };
    if (mainDeptFilter) params.main_department_id = Number(mainDeptFilter);
    if (subDeptFilter) params.sub_department_id = Number(subDeptFilter);
    if (refreshTrigger > 0) params._t = refreshTrigger;
    return params;
  }, [todayStr, mainDeptFilter, subDeptFilter, refreshTrigger]);

  const hasActiveDeptFilter = (isAdmin && !!mainDeptFilter) || !!subDeptFilter;

  return (
    <div className="flex flex-col h-[calc(100vh-80px)] space-y-2.5">
      {/* Sleek, Single-Line Desktop Top Toolbar (Zero Vertical Bloat) */}
      <div className="flex flex-wrap items-center justify-between gap-2 bg-white px-3.5 py-2 rounded-xl border border-app-border shadow-sm flex-shrink-0">
        {/* Left: Section Title & Today Date Badge */}
        <div className="flex items-center space-x-2.5">
          <div className="p-1.5 rounded-lg bg-primary/10 text-primary">
            <Layers className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm sm:text-base font-extrabold text-app-text tracking-tight flex items-center space-x-2">
              <span>Today's Shift Logs</span>
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-primary/10 text-primary border border-primary/20">
                <Calendar className="w-3 h-3 mr-1" />
                {todayFormatted}
              </span>
            </h2>
          </div>
        </div>

        {/* Right: Inline Department Filters & Refresh */}
        <div className="flex items-center space-x-2">
          {/* Main Department */}
          <div className="relative">
            <select
              value={mainDeptFilter}
              onChange={handleMainDeptChange}
              disabled={!isAdmin && !!user?.main_department_id}
              className="pl-7 pr-3 py-1.5 rounded-lg border border-app-border text-xs bg-gray-50/80 hover:bg-white text-app-text font-medium focus:outline-none focus:ring-1 focus:ring-primary disabled:opacity-60 transition-colors"
            >
              <option value="">{isAdmin ? 'All Main Depts' : (user?.main_department_name || 'My Dept')}</option>
              {mainDepartments.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
            <Building2 className="w-3.5 h-3.5 text-app-muted absolute left-2 top-2 pointer-events-none" />
          </div>

          {/* Sub-Department */}
          <div className="relative">
            <select
              value={subDeptFilter}
              onChange={(e) => setSubDeptFilter(e.target.value)}
              className="pl-7 pr-3 py-1.5 rounded-lg border border-app-border text-xs bg-gray-50/80 hover:bg-white text-app-text font-medium focus:outline-none focus:ring-1 focus:ring-primary transition-colors"
            >
              <option value="">All Sub-Depts</option>
              {filteredSubDepartments.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <FolderTree className="w-3.5 h-3.5 text-app-muted absolute left-2 top-2 pointer-events-none" />
          </div>

          {/* Reset button if active */}
          {hasActiveDeptFilter && (
            <button
              type="button"
              onClick={handleResetFilters}
              title="Clear Department Filter"
              className="inline-flex items-center space-x-1 px-2 py-1.5 rounded-lg text-xs font-semibold text-rose-600 bg-rose-50 hover:bg-rose-100 border border-rose-200 transition-colors"
            >
              <RotateCcw className="w-3 h-3" />
              <span className="hidden sm:inline">Reset</span>
            </button>
          )}

          {/* Refresh button */}
          <button
            type="button"
            onClick={() => setRefreshTrigger((prev) => prev + 1)}
            title="Refresh Today's Shifts"
            className="inline-flex items-center space-x-1 px-2.5 py-1.5 text-xs font-semibold rounded-lg bg-gray-100 hover:bg-gray-200 text-app-text border border-app-border transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Refresh</span>
          </button>
        </div>
      </div>

      {/* Main 3 Cards Container — Fills Desktop Viewport with Zero Page Scroll */}
      <div className="flex-1 min-h-0">
        <TodayShiftLogsSection
          isAdmin={isAdmin}
          filterParams={activeFilterParams}
          showHeader={false}
          compactDesktop={true}
        />
      </div>
    </div>
  );
}
