import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../services/api';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  Activity,
  CheckCircle2,
  AlertTriangle,
  Users,
  TrendingUp,
  Building2,
  Clock,
  Layers,
} from 'lucide-react';

export function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getDashboardStats()
      .then(setStats)
      .catch(() => setStats(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner message="Calculating operational analytics from database..." />;
  if (!stats) return <div className="text-center p-8 text-status-error text-xs">Failed to load system analytics.</div>;

  return (
    <div className="space-y-6">
      {/* Executive Overview Banner with Bosch Supergraphic Spectrum */}
      <div className="card relative overflow-hidden p-6 text-white shadow-lg border-0 bg-slate-900">
        <div
          className="absolute inset-0 bg-cover bg-center opacity-30"
          style={{ backgroundImage: `url('${import.meta.env.BASE_URL}bosch-supergraphic.png')` }}
        />
        <div className="absolute inset-0 bg-gradient-to-r from-slate-950/95 via-slate-900/80 to-slate-900/40 pointer-events-none" />
        <div className="absolute top-0 left-0 right-0 h-1 bosch-spectrum-bar" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center space-x-2 px-2.5 py-1 rounded-full bg-white/10 backdrop-blur-sm text-cyan-300 text-xs font-semibold mb-2 border border-white/10">
              <Activity className="w-3.5 h-3.5 text-cyan-400" />
              <span>Industrial Operations Control</span>
            </div>
            <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-white">Executive Operations Overview</h2>
            <p className="text-xs text-gray-300 mt-1 max-w-2xl">
              Real-time facility production metrics, target outcomes, department performance, and shift continuity compliance.
            </p>
          </div>

          <Link
            to="/admin/today-shifts"
            className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-bold shadow-md transition-all self-start md:self-center"
          >
            <Clock className="w-4 h-4 text-cyan-300" />
            <span>Go to Today's Shift Logs &rarr;</span>
          </Link>
        </div>
      </div>


      {/* Top 4 Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Total Logs */}
        <div className="card p-5 border-l-4 border-l-primary">
          <div className="flex items-center justify-between text-app-muted mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Total Shift Logs</span>
            <Layers className="w-5 h-5 text-primary" />
          </div>
          <div className="text-3xl font-extrabold text-app-text">{stats.total_logs}</div>
          <p className="text-[11px] text-app-muted mt-1">Recorded operations across facility</p>
        </div>

        {/* Card 2: Target Achievement Rate */}
        <div className="card p-5 border-l-4 border-l-action">
          <div className="flex items-center justify-between text-app-muted mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Target Achievement</span>
            <CheckCircle2 className="w-5 h-5 text-action" />
          </div>
          <div className="text-3xl font-extrabold text-app-text">
            {stats.achievement_rate_pct}%
          </div>
          <p className="text-[11px] text-action font-medium mt-1">
            {stats.achieved_count} achieved / {stats.unachieved_count} unachieved
          </p>
        </div>

        {/* Card 3: Pending Handovers */}
        <div className="card p-5 border-l-4 border-l-accent">
          <div className="flex items-center justify-between text-app-muted mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Pending Handovers</span>
            <AlertTriangle className="w-5 h-5 text-accent" />
          </div>
          <div className="text-3xl font-extrabold text-app-text">{stats.pending_handovers_count}</div>
          <p className="text-[11px] text-accent font-medium mt-1">Requiring oncoming shift review</p>
        </div>

        {/* Card 4: Active Supervisors */}
        <div className="card p-5 border-l-4 border-l-status-info">
          <div className="flex items-center justify-between text-app-muted mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Supervisors</span>
            <Users className="w-5 h-5 text-status-info" />
          </div>
          <div className="text-3xl font-extrabold text-app-text">{stats.active_supervisors}</div>
          <p className="text-[11px] text-app-muted mt-1">
            Active accounts ({stats.total_supervisors} total registered)
          </p>
        </div>
      </div>

      {/* Grid: Shift Distribution & Department Performance */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Shift Distribution Card */}
        <div className="card p-6 lg:col-span-1">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-app-border">
            <div className="flex items-center space-x-2">
              <Clock className="w-4 h-4 text-primary" />
              <h3 className="font-bold text-sm text-app-text">Shift Breakdown</h3>
            </div>
            <span className="text-[11px] text-app-muted">By Period</span>
          </div>

          <div className="space-y-4">
            {stats.shifts.map((s) => {
              const total = s.total_logs;
              const achievedPct = total > 0 ? Math.round((s.achieved_count / total) * 100) : 0;
              const shiftNames = {
                first: 'First Shift (A)',
                second: 'Second Shift (B)',
                third: 'Third Shift (C)',
              };

              return (
                <div key={s.shift_type} className="p-3 rounded-lg bg-gray-50 border border-app-border">
                  <div className="flex items-center justify-between text-xs font-semibold text-app-text mb-1">
                    <span>{shiftNames[s.shift_type] || s.shift_type}</span>
                    <span className="font-mono text-primary">{s.total_logs} logs</span>
                  </div>

                  <div className="w-full bg-gray-200 h-2 rounded-full overflow-hidden mb-2">
                    <div
                      className="bg-action h-full rounded-full transition-all duration-300"
                      style={{ width: `${achievedPct}%` }}
                    />
                  </div>

                  <div className="flex justify-between text-[11px] text-app-muted">
                    <span className="text-primary font-medium">{s.achieved_count} Achieved</span>
                    <span className="text-accent font-medium">{s.unachieved_count} Incomplete</span>
                    <span className="font-bold">{achievedPct}% Success</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Department Breakdown Card */}
        <div className="card p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-app-border">
            <div className="flex items-center space-x-2">
              <Building2 className="w-4 h-4 text-primary" />
              <h3 className="font-bold text-sm text-app-text">Departmental Operations</h3>
            </div>
            <span className="text-[11px] text-app-muted">{stats.departments.length} Active Departments</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-gray-50 text-app-muted uppercase tracking-wider text-[11px] border-b border-app-border">
                  <th className="py-2.5 px-3 font-semibold">Department</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Total Logs</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Achieved</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Incomplete</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Pending Handovers</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {stats.departments.map((d) => (
                  <tr key={d.department_id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="py-3 px-3 font-semibold">{d.department_name}</td>
                    <td className="py-3 px-3 text-center font-bold text-app-text">{d.total_logs}</td>
                    <td className="py-3 px-3 text-center text-primary font-semibold">{d.achieved_count}</td>
                    <td className="py-3 px-3 text-center text-accent font-semibold">{d.unachieved_count}</td>
                    <td className="py-3 px-3 text-center">
                      {d.pending_handovers > 0 ? (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800">
                          {d.pending_handovers}
                        </span>
                      ) : (
                        <span className="text-app-muted">0</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
