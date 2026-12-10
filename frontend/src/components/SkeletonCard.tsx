import React from 'react';

export const SkeletonCard: React.FC<{ className?: string }> = ({ className = '' }) => (
  <div
    className={`glass-panel rounded-2xl p-6 animate-pulse ${className}`}
    aria-busy="true"
    aria-label="Loading content"
  >
    <div className="h-4 w-28 rounded bg-purple-500/20 mb-4" />
    <div className="h-8 w-20 rounded bg-purple-400/25 mb-3" />
    <div className="h-3 w-full rounded bg-white/10" />
  </div>
);

export const DashboardSkeleton: React.FC = () => (
  <div className="space-y-6">
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      <SkeletonCard />
      <SkeletonCard />
      <SkeletonCard />
      <SkeletonCard />
    </div>
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <SkeletonCard className="lg:col-span-2 h-72" />
      <SkeletonCard className="h-72" />
    </div>
  </div>
);
