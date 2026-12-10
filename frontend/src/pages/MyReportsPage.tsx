import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Lock, Search, MapPin, Calendar, Plus } from 'lucide-react';
import { api } from '../services/api';
import { ITEM_CATEGORIES, type ItemOwnerView, type ItemPublicView } from '../types';
import { GlassCard } from '../components/GlassCard';
import { ProtectedImage } from '../components/ProtectedImage';
import { SkeletonCard } from '../components/SkeletonCard';

export const MyReportsPage: React.FC = () => {
  const [tab, setTab] = useState<'mine' | 'discover'>('mine');
  const [myItems, setMyItems] = useState<ItemOwnerView[]>([]);
  const [discoverItems, setDiscoverItems] = useState<ItemPublicView[]>([]);
  const [categoryFilter, setCategoryFilter] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.getMyItems(),
      api.discoverItems(categoryFilter ? { category: categoryFilter } : undefined),
    ])
      .then(([mine, disc]) => {
        setMyItems(mine);
        setDiscoverItems(disc);
      })
      .finally(() => setLoading(false));
  }, [categoryFilter]);

  const activeList: Array<ItemOwnerView | ItemPublicView> =
    tab === 'mine' ? myItems : discoverItems;

  const filtered = activeList.filter((item) => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      item.title.toLowerCase().includes(q) ||
      item.description.toLowerCase().includes(q) ||
      item.general_location.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-display font-bold text-white">Reports Directory</h2>
          <p className="text-sm text-[#A1A1AA]">
            Manage your reports or browse privacy-sanitized network listings.
          </p>
        </div>
        <div className="flex gap-2.5">
          <Link
            to="/report-lost"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-xs font-semibold text-white"
          >
            <Plus className="w-4 h-4" />
            <span>Lost Report</span>
          </Link>
          <Link
            to="/report-found"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white/5 border border-purple-500/30 text-xs font-semibold text-white"
          >
            <Plus className="w-4 h-4 text-[#C084FC]" />
            <span>Found Report</span>
          </Link>
        </div>
      </div>

      {/* Filter Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-xl bg-[#0D0B14] p-1 border border-purple-500/20 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setTab('mine')}
            className={`px-4 py-2 rounded-lg transition-colors ${
              tab === 'mine' ? 'bg-[#A855F7] text-white' : 'text-[#A1A1AA] hover:text-white'
            }`}
          >
            My Reports ({myItems.length})
          </button>
          <button
            type="button"
            onClick={() => setTab('discover')}
            className={`px-4 py-2 rounded-lg transition-colors ${
              tab === 'discover' ? 'bg-[#A855F7] text-white' : 'text-[#A1A1AA] hover:text-white'
            }`}
          >
            Public Network Feed ({discoverItems.length})
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="w-4 h-4 text-[#A1A1AA] absolute left-3 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search reports..."
              aria-label="Search reports"
              className="pl-9 pr-3 py-2 rounded-xl bg-[#0D0B14] border border-purple-500/25 text-xs text-white"
            />
          </div>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            aria-label="Filter by category"
            className="px-3 py-2 rounded-xl bg-[#0D0B14] border border-purple-500/25 text-xs text-white"
          >
            <option value="">All Categories</option>
            {ITEM_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
        </div>
      ) : filtered.length === 0 ? (
        <GlassCard className="p-10 text-center space-y-2">
          <p className="text-base font-semibold text-white">No matching reports</p>
          <p className="text-xs text-[#A1A1AA]">
            {tab === 'mine'
              ? 'Submit a Lost or Found report to start tracking recoveries.'
              : 'No public reports match your current filter.'}
          </p>
        </GlassCard>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filtered.map((item) => {
            const ownerItem = 'distinguishing_features' in item ? (item as ItemOwnerView) : null;
            return (
              <GlassCard key={item.id} className="p-5 flex flex-col justify-between space-y-4">
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`text-[10px] font-mono uppercase px-2.5 py-0.5 rounded-full border ${
                        item.report_type === 'lost'
                          ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                          : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                      }`}
                    >
                      {item.report_type}
                    </span>
                    <span className="text-[11px] font-mono text-purple-200 capitalize">
                      {item.status.replace('_', ' ')}
                    </span>
                  </div>

                  <ProtectedImage
                    imageUrl={item.image_url}
                    imageRestricted={item.image_restricted}
                    alt={item.title}
                    className="w-full h-40 object-cover rounded-xl"
                  />

                  <div>
                    <h3 className="font-display font-semibold text-base text-white">
                      {item.title}
                    </h3>
                    <p className="text-xs text-[#C084FC] mt-0.5">
                      {item.category} • {item.color}
                      {item.brand ? ` • ${item.brand}` : ''}
                    </p>
                  </div>

                  <p className="text-xs text-[#A1A1AA] line-clamp-3">{item.description}</p>

                  {ownerItem?.distinguishing_features && (
                    <div className="rounded-lg bg-purple-950/30 border border-purple-500/25 p-2.5 text-[11px] space-y-1">
                      <div className="flex items-center gap-1 text-[#C084FC] font-semibold">
                        <Lock className="w-3 h-3" />
                        <span>Private Finder Notes (Visible Only to You)</span>
                      </div>
                      <p className="text-purple-100">{ownerItem.distinguishing_features}</p>
                    </div>
                  )}
                </div>

                <div className="pt-3 border-t border-white/10 space-y-1 text-[11px] text-[#A1A1AA]">
                  <div className="flex items-center gap-1.5">
                    <MapPin className="w-3.5 h-3.5 text-[#C084FC]" />
                    <span>{item.general_location}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-[#C084FC]" />
                    <span>{new Date(item.event_time).toLocaleString()}</span>
                  </div>
                </div>
              </GlassCard>
            );
          })}
        </div>
      )}
    </div>
  );
};
