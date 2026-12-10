import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  AlertCircle,
  Lock,
  ArrowLeft,
  ArrowRight,
  Sparkles,
} from 'lucide-react';
import {
  ITEM_CATEGORIES,
  type ImageUploadResponse,
  type ItemCategory,
  type ItemOwnerView,
  type ReportType,
} from '../types';
import { api, ApiError } from '../services/api';
import { GlassCard } from '../components/GlassCard';
import { ImageDropzone } from '../components/ImageDropzone';

interface ReportItemPageProps {
  mode: ReportType;
}

export const ReportItemPage: React.FC<ReportItemPageProps> = ({ mode }) => {
  const isFound = mode === 'found';
  const [step, setStep] = useState<1 | 2 | 3>(1);

  const [title, setTitle] = useState('');
  const [category, setCategory] = useState<ItemCategory>('Electronics');
  const [color, setColor] = useState('');
  const [brand, setBrand] = useState('');
  const [eventTime, setEventTime] = useState(() => {
    const now = new Date();
    now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
    return now.toISOString().slice(0, 16);
  });
  const [generalLocation, setGeneralLocation] = useState('');
  const [description, setDescription] = useState('');
  const [additionalCharacteristics, setAdditionalCharacteristics] = useState('');
  const [distinguishingFeatures, setDistinguishingFeatures] = useState('');
  const [exactStorageLocation, setExactStorageLocation] = useState('');
  const [uploadedImage, setUploadedImage] = useState<ImageUploadResponse | null>(null);

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submittedItem, setSubmittedItem] = useState<ItemOwnerView | null>(null);

  const validateStep1 = (): boolean => {
    if (title.trim().length < 2) {
      setError('Item name must be at least 2 characters.');
      return false;
    }
    if (color.trim().length < 2) {
      setError('Please enter the primary color.');
      return false;
    }
    setError(null);
    return true;
  };

  const validateStep2 = (): boolean => {
    if (!eventTime) {
      setError('Please provide the approximate date and time.');
      return false;
    }
    if (generalLocation.trim().length < 2) {
      setError('Please provide the general location.');
      return false;
    }
    if (description.trim().length < 10) {
      setError('Description must be at least 10 characters.');
      return false;
    }
    if (isFound && distinguishingFeatures.trim().length < 5) {
      setError(
        'Please supply confidential distinguishing features (minimum 5 chars) for ownership verification.'
      );
      return false;
    }
    setError(null);
    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateStep1() || !validateStep2()) return;

    setSubmitting(true);
    setError(null);
    try {
      const isoTime = new Date(eventTime).toISOString();
      let created: ItemOwnerView;
      if (isFound) {
        created = await api.createFoundItem({
          title: title.trim(),
          category,
          color: color.trim(),
          brand: brand.trim() || null,
          event_time: isoTime,
          general_location: generalLocation.trim(),
          description: description.trim(),
          distinguishing_features: distinguishingFeatures.trim(),
          exact_storage_location: exactStorageLocation.trim() || null,
          image_id: uploadedImage?.image_id || null,
        });
      } else {
        created = await api.createLostItem({
          title: title.trim(),
          category,
          color: color.trim(),
          brand: brand.trim() || null,
          event_time: isoTime,
          general_location: generalLocation.trim(),
          description: description.trim(),
          additional_characteristics: additionalCharacteristics.trim() || null,
          image_id: uploadedImage?.image_id || null,
        });
      }
      setSubmittedItem(created);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to submit report.');
    } finally {
      setSubmitting(false);
    }
  };

  if (submittedItem) {
    return (
      <GlassCard className="p-8 max-w-2xl mx-auto text-center space-y-5">
        <div className="w-14 h-14 rounded-2xl bg-[#22C55E]/15 border border-[#22C55E]/35 flex items-center justify-center mx-auto">
          <CheckCircle2 className="w-7 h-7 text-[#22C55E]" />
        </div>
        <h2 className="text-2xl font-display font-bold text-white">
          {isFound ? 'Found Item Secured in Vault' : 'Lost Report Published'}
        </h2>
        <p className="text-sm text-[#A1A1AA]">
          <strong className="text-white">{submittedItem.title}</strong> has been indexed by Agent 1
          and scanned for candidate matches across active network reports.
        </p>

        {submittedItem.ai_analysis && (
          <div className="rounded-xl bg-[#0D0B14] border border-purple-500/25 p-4 text-left text-xs space-y-1.5">
            <div className="flex items-center gap-1.5 font-semibold text-[#C084FC]">
              <Sparkles className="w-4 h-4" />
              <span>Agent 1 Analysis ({submittedItem.ai_analysis.status})</span>
            </div>
            <p className="text-[#F8FAFC]">{submittedItem.ai_analysis.summary}</p>
          </div>
        )}

        <div className="flex flex-wrap justify-center gap-3 pt-2">
          <Link
            to="/matches"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-white text-sm font-semibold shadow-neon"
          >
            <span>Explore AI Match Center</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
          <button
            type="button"
            onClick={() => {
              setSubmittedItem(null);
              setStep(1);
              setTitle('');
              setColor('');
              setBrand('');
              setGeneralLocation('');
              setDescription('');
              setAdditionalCharacteristics('');
              setDistinguishingFeatures('');
              setExactStorageLocation('');
              setUploadedImage(null);
            }}
            className="px-5 py-2.5 rounded-xl bg-white/5 hover:bg-white/10 border border-white/15 text-sm font-medium text-white"
          >
            Submit Another Report
          </button>
        </div>
      </GlassCard>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-display font-bold text-white">
          {isFound ? 'Report Found Item' : 'Report Lost Item'}
        </h2>
        <p className="text-sm text-[#A1A1AA] mt-1">
          {isFound
            ? 'Confidential identifying traits and exact storage locations remain strictly hidden from public listings.'
            : 'Provide clear visual and contextual details so Findora AI can scan for matching found reports.'}
        </p>
      </div>

      {/* Step Indicator */}
      <div className="grid grid-cols-3 gap-2">
        {[
          { num: 1, label: '1. Item Identity' },
          { num: 2, label: '2. Context & Privacy' },
          { num: 3, label: '3. Photo & Submit' },
        ].map((s) => (
          <div
            key={s.num}
            className={`px-3 py-2.5 rounded-xl border text-xs font-semibold text-center transition-colors ${
              step === s.num
                ? 'bg-[#A855F7]/20 border-[#C084FC]/50 text-white'
                : step > s.num
                ? 'bg-[#22C55E]/10 border-[#22C55E]/30 text-[#22C55E]'
                : 'bg-[#0D0B14] border-white/10 text-[#A1A1AA]'
            }`}
          >
            {s.label}
          </div>
        ))}
      </div>

      <GlassCard className="p-6 sm:p-8">
        <form onSubmit={handleSubmit} className="space-y-5" noValidate>
          {step === 1 && (
            <div className="space-y-4">
              <div>
                <label htmlFor="item-title" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                  Item Name *
                </label>
                <input
                  id="item-title"
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder={isFound ? 'e.g., Matte Black Wireless Earbuds Case' : 'e.g., Sony XM5 Earbuds'}
                  className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                  required
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="item-category" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    Category *
                  </label>
                  <select
                    id="item-category"
                    value={category}
                    onChange={(e) => setCategory(e.target.value as ItemCategory)}
                    className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                  >
                    {ITEM_CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="item-color" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    Primary Color *
                  </label>
                  <input
                    id="item-color"
                    type="text"
                    value={color}
                    onChange={(e) => setColor(e.target.value)}
                    placeholder="e.g., Matte Black, Silver, Navy"
                    className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                    required
                  />
                </div>
              </div>

              <div>
                <label htmlFor="item-brand" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                  Brand (Optional)
                </label>
                <input
                  id="item-brand"
                  type="text"
                  value={brand}
                  onChange={(e) => setBrand(e.target.value)}
                  placeholder="e.g., Apple, Sony, Bellroy, Samsonite"
                  className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                />
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="item-time" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    {isFound ? 'Found Date & Approximate Time *' : 'Approximate Lost Date & Time *'}
                  </label>
                  <input
                    id="item-time"
                    type="datetime-local"
                    value={eventTime}
                    onChange={(e) => setEventTime(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                    required
                  />
                </div>

                <div>
                  <label htmlFor="item-location" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    General Location *
                  </label>
                  <input
                    id="item-location"
                    type="text"
                    value={generalLocation}
                    onChange={(e) => setGeneralLocation(e.target.value)}
                    placeholder="e.g., Central Library 2nd Floor"
                    className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                    required
                  />
                </div>
              </div>

              <div>
                <label htmlFor="item-description" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                  {isFound ? 'Public Summary Description * (Avoid private marks here)' : 'Detailed Description *'}
                </label>
                <textarea
                  id="item-description"
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder={
                    isFound
                      ? 'Describe general appearance only (shape, color, general condition).'
                      : 'Describe appearance, model, condition, and where you last saw it.'
                  }
                  className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                  required
                />
              </div>

              {!isFound ? (
                <div>
                  <label htmlFor="item-extra" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                    Additional Identifying Characteristics (Optional)
                  </label>
                  <textarea
                    id="item-extra"
                    rows={2}
                    value={additionalCharacteristics}
                    onChange={(e) => setAdditionalCharacteristics(e.target.value)}
                    placeholder="Engravings, stickers, contents, or scratches only you would recognize."
                    className="w-full px-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white"
                  />
                </div>
              ) : (
                <div className="rounded-xl bg-purple-950/25 border border-[#A855F7]/35 p-4 space-y-3">
                  <div className="flex items-center gap-2 text-xs font-semibold text-[#C084FC]">
                    <Lock className="w-4 h-4" />
                    <span>Confidential Verification Vault (Never Shown Publicly)</span>
                  </div>
                  <div>
                    <label htmlFor="found-features" className="block text-xs font-medium text-[#F8FAFC] mb-1.5">
                      Private Distinguishing Features *
                    </label>
                    <textarea
                      id="found-features"
                      rows={2}
                      value={distinguishingFeatures}
                      onChange={(e) => setDistinguishingFeatures(e.target.value)}
                      placeholder="Specific sticker, engraving, wallpaper, keychain, or contents inside — used by Agent 3 to verify the true owner."
                      className="w-full px-4 py-2.5 rounded-xl bg-[#07070B] border border-purple-500/30 text-sm text-white"
                      required
                    />
                  </div>
                  <div>
                    <label htmlFor="found-storage" className="block text-xs font-medium text-[#A1A1AA] mb-1.5">
                      Exact Storage Location (Private Custodian Note, Optional)
                    </label>
                    <input
                      id="found-storage"
                      type="text"
                      value={exactStorageLocation}
                      onChange={(e) => setExactStorageLocation(e.target.value)}
                      placeholder="e.g., Security Desk Safe Drawer B-4"
                      className="w-full px-4 py-2.5 rounded-xl bg-[#07070B] border border-purple-500/25 text-sm text-white"
                    />
                  </div>
                </div>
              )}
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <ImageDropzone uploadedImage={uploadedImage} onUploaded={setUploadedImage} />
              <div className="rounded-xl bg-[#0D0B14] border border-white/10 p-4 text-xs space-y-1.5">
                <div className="font-semibold text-white">Submission Summary</div>
                <div className="text-[#A1A1AA]">
                  {title} • {category} • {color} • {generalLocation}
                </div>
                {isFound && (
                  <div className="text-[#22C55E] flex items-center gap-1.5 pt-1">
                    <Lock className="w-3.5 h-3.5" />
                    <span>
                      Distinguishing features and photo remain encrypted &amp; restricted from public listings.
                    </span>
                  </div>
                )}
              </div>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="flex items-center gap-2 text-xs text-[#EF4444] bg-[#EF4444]/10 border border-[#EF4444]/30 rounded-xl px-4 py-3"
            >
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div className="flex items-center justify-between pt-2">
            {step > 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => (s === 3 ? 2 : 1))}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-xs font-semibold text-white"
              >
                <ArrowLeft className="w-4 h-4" />
                <span>Previous</span>
              </button>
            ) : (
              <div />
            )}

            {step < 3 ? (
              <button
                type="button"
                onClick={() => {
                  if (step === 1 && validateStep1()) setStep(2);
                  else if (step === 2 && validateStep2()) setStep(3);
                }}
                className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-white text-xs font-semibold shadow-neon"
              >
                <span>Continue</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] hover:from-[#C084FC] hover:to-[#A855F7] disabled:opacity-60 text-white text-xs font-semibold shadow-neon"
              >
                <span>{submitting ? 'Analyzing & Publishing...' : 'Submit Report & Scan Matches'}</span>
              </button>
            )}
          </div>
        </form>
      </GlassCard>
    </div>
  );
};
