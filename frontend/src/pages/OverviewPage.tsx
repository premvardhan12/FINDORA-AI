import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
} from 'recharts';
import {
  SearchX,
  PackageCheck,
  Sparkles,
  CheckCircle2,
  ArrowRight,
  Activity,
  AlertCircle,
} from 'lucide-react';
import { api, ApiError } from '../services/api';
import type { DashboardAnalytics } from '../types';
import { GlassCard } from '../components/GlassCard';
import { AnimatedCounter } from '../components/AnimatedCounter';
import { DashboardSkeleton } from '../components/SkeletonCard';

export const OverviewPage: React.FC = () => {
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getDashboardAnalytics()
      .then((res) => {
        if (active) {
          setData(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof ApiError ? err.message : 'Unable to load dashboard analytics.');
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <DashboardSkeleton />;

  if (error || !data) {
    return (
      <GlassCard className="p-6 border-[#EF4444]/40 flex items-center gap-3 text-sm text-[#EF4444]">
        <AlertCircle className="w-5 h-5 shrink-0" />
        <span>{error || 'Dashboard analytics unavailable.'}</span>
      </GlassCard>
    );
  }

  const kpis = [
    {
      label: 'Total Lost Reports',
      value: data.total_lost_reports,
      icon: SearchX,
      accent: 'text-rose-400',
      bg: 'bg-rose-500/15 border-rose-500/30',
    },
    {
      label: 'Total Found Reports',
      value: data.total_found_reports,
      icon: PackageCheck,
      accent: 'text-[#C084FC]',
      bg: 'bg-purple-500/15 border-purple-500/30',
    },
    {
      label: 'Potential AI Matches',
      value: data.potential_ai_matches,
      icon: Sparkles,
      accent: 'text-[#A855F7]',
      bg: 'bg-[#A855F7]/20 border-[#A855F7]/35',
    },
    {
      label: 'Successfully Recovered Items',
      value: data.successfully_recovered_items,
      icon: CheckCircle2,
      accent: 'text-[#22C55E]',
      bg: 'bg-[#22C55E]/15 border-[#22C55E]/30',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Quick Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-display font-bold text-white">
            Intelligence Overview
          </h2>
          <p className="text-xs sm:text-sm text-[#A1A1AA]">
            Live metrics computed directly from persisted reports, matches, and recovery records.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/report-lost"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-white text-xs font-semibold shadow-neon"
          >
            <SearchX className="w-4 h-4" />
            <span>Report Lost</span>
          </Link>
          <Link
            to="/report-found"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 hover:bg-purple-500/20 border border-purple-500/30 text-white text-xs font-semibold"
          >
            <PackageCheck className="w-4 h-4 text-[#C084FC]" />
            <span>Report Found</span>
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <GlassCard key={kpi.label} className="p-5 flex items-center justify-between">
              <div>
                <div className="text-xs text-[#A1A1AA] font-medium">{kpi.label}</div>
                <div className="text-3xl font-display font-bold text-white mt-1.5">
                  <AnimatedCounter value={kpi.value} />
                </div>
              </div>
              <div
                className={`w-12 h-12 rounded-xl border flex items-center justify-center ${kpi.bg}`}
              >
                <Icon className={`w-6 h-6 ${kpi.accent}`} />
              </div>
            </GlassCard>
          );
        })}
      </div>

      {/* Progress & Secondary Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <GlassCard className="p-5">
          <div className="text-xs text-[#A1A1AA]">Recovery Progress Rate</div>
          <div className="flex items-baseline justify-between mt-2">
            <span className="text-2xl font-display font-bold text-[#22C55E]">
              <AnimatedCounter value={data.recovery_rate_percent} decimals={1} suffix="%" />
            </span>
            <span className="text-xs text-[#A1A1AA]">
              {data.successfully_recovered_items} / {data.total_lost_reports} recovered
            </span>
          </div>
          <div className="w-full h-2 rounded-full bg-white/10 mt-3 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[#8B5CF6] to-[#22C55E] transition-all duration-500"
              style={{ width: `${Math.min(100, data.recovery_rate_percent)}%` }}
            />
          </div>
        </GlassCard>

        <GlassCard className="p-5">
          <div className="text-xs text-[#A1A1AA]">Average Match Confidence</div>
          <div className="flex items-baseline justify-between mt-2">
            <span className="text-2xl font-display font-bold text-[#C084FC]">
              <AnimatedCounter value={data.average_match_confidence} decimals={1} suffix="%" />
            </span>
            <span className="text-xs text-[#A1A1AA]">Hybrid validated score</span>
          </div>
          <div className="w-full h-2 rounded-full bg-white/10 mt-3 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[#A855F7] to-[#C084FC] transition-all duration-500"
              style={{ width: `${Math.min(100, data.average_match_confidence)}%` }}
            />
          </div>
        </GlassCard>

        <GlassCard className="p-5">
          <div className="text-xs text-[#A1A1AA]">Pending Ownership Verifications</div>
          <div className="flex items-baseline justify-between mt-2">
            <span className="text-2xl font-display font-bold text-[#F59E0B]">
              <AnimatedCounter value={data.pending_verifications} />
            </span>
            <Link
              to="/recovery"
              className="text-xs text-[#C084FC] hover:underline inline-flex items-center gap-1"
            >
              <span>Review queue</span>
              <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          <p className="text-xs text-[#A1A1AA] mt-2">
            Human confirmation required prior to item handover.
          </p>
        </GlassCard>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <GlassCard className="lg:col-span-7 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-display font-semibold text-white">
                7-Day Reporting &amp; Match Activity
              </h3>
              <p className="text-xs text-[#A1A1AA]">Real daily counts from database timestamps</p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.activity_trend}>
                <defs>
                  <linearGradient id="lostGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#A855F7" stopOpacity={0.45} />
                    <stop offset="95%" stopColor="#A855F7" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="foundGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22C55E" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#22C55E" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                <XAxis dataKey="date" stroke="#A1A1AA" fontSize={11} />
                <YAxis stroke="#A1A1AA" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0D0B14',
                    borderColor: 'rgba(168,85,247,0.4)',
                    borderRadius: 12,
                    fontSize: 12,
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="lost"
                  name="Lost"
                  stroke="#A855F7"
                  fillOpacity={1}
                  fill="url(#lostGrad)"
                />
                <Area
                  type="monotone"
                  dataKey="found"
                  name="Found"
                  stroke="#22C55E"
                  fillOpacity={1}
                  fill="url(#foundGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard className="lg:col-span-5 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-display font-semibold text-white">
              Category &amp; Confidence Distribution
            </h3>
            <p className="text-xs text-[#A1A1AA]">Reports grouped by category</p>
          </div>
          {data.category_breakdown.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.category_breakdown}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="category" stroke="#A1A1AA" fontSize={11} />
                  <YAxis stroke="#A1A1AA" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D0B14',
                      borderColor: 'rgba(168,85,247,0.4)',
                      borderRadius: 12,
                      fontSize: 12,
                    }}
                  />
                  <Bar dataKey="lost" name="Lost" fill="#A855F7" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="found" name="Found" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="recovered" name="Recovered" fill="#22C55E" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-center border border-dashed border-purple-500/20 rounded-xl p-6">
              <p className="text-sm font-medium text-white">No reports recorded yet</p>
              <p className="text-xs text-[#A1A1AA] mt-1">
                Submit a lost or found report to populate real category analytics.
              </p>
            </div>
          )}
        </GlassCard>
      </div>

      {/* Recent Reports & Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <GlassCard className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-display font-semibold text-white">Your Recent Reports</h3>
            <Link to="/my-reports" className="text-xs text-[#C084FC] hover:underline">
              View all
            </Link>
          </div>
          {data.recent_reports.length > 0 ? (
            <div className="space-y-2.5">
              {data.recent_reports.map((rep) => (
                <div
                  key={rep.id}
                  className="flex items-center justify-between gap-3 rounded-xl bg-[#0D0B14] border border-white/10 px-4 py-3"
                >
                  <div>
                    <div className="text-sm font-medium text-white">{rep.title}</div>
                    <div className="text-xs text-[#A1A1AA]">
                      {rep.category} • {rep.general_location}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span
                      className={`text-[10px] uppercase font-mono px-2 py-0.5 rounded-full ${
                        rep.report_type === 'lost'
                          ? 'bg-rose-500/15 text-rose-300'
                          : 'bg-emerald-500/15 text-emerald-300'
                      }`}
                    >
                      {rep.report_type}
                    </span>
                    <span className="text-[11px] font-mono text-purple-200 capitalize">
                      {rep.status.replace('_', ' ')}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-white/15 p-6 text-center text-xs text-[#A1A1AA]">
              You have not filed any reports yet.
            </div>
          )}
        </GlassCard>

        <GlassCard className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-display font-semibold text-white flex items-center gap-2">
              <Activity className="w-4 h-4 text-[#C084FC]" />
              <span>Recent Activity &amp; Alerts</span>
            </h3>
            <Link to="/notifications" className="text-xs text-[#C084FC] hover:underline">
              Inbox
            </Link>
          </div>
          {data.recent_activity.length > 0 ? (
            <div className="space-y-2.5">
              {data.recent_activity.map((act) => (
                <div
                  key={act.id}
                  className="rounded-xl bg-[#0D0B14] border border-white/10 px-4 py-3 space-y-1"
                >
                  <div className="text-xs font-semibold text-white">{act.title}</div>
                  <div className="text-xs text-[#A1A1AA] line-clamp-2">{act.detail}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-white/15 p-6 text-center text-xs text-[#A1A1AA]">
              No activity alerts yet. Alerts appear automatically when AI matches or recovery requests occur.
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
};
