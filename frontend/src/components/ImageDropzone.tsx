import React, { useRef, useState } from 'react';
import { UploadCloud, ShieldCheck, X, AlertCircle } from 'lucide-react';
import { api, ApiError } from '../services/api';
import type { ImageUploadResponse } from '../types';

interface ImageDropzoneProps {
  uploadedImage: ImageUploadResponse | null;
  onUploaded: (img: ImageUploadResponse | null) => void;
}

const ALLOWED_MIME = new Set(['image/jpeg', 'image/png', 'image/webp']);
const MAX_BYTES = 5 * 1024 * 1024;

export const ImageDropzone: React.FC<ImageDropzoneProps> = ({
  uploadedImage,
  onUploaded,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [progress, setProgress] = useState<number>(0);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFile = async (file: File) => {
    setError(null);
    if (!ALLOWED_MIME.has(file.type)) {
      setError('Only JPEG, PNG, and WEBP image files are accepted.');
      return;
    }
    if (file.size > MAX_BYTES) {
      setError('Image must be 5 MB or smaller.');
      return;
    }

    const localPreview = URL.createObjectURL(file);
    setPreviewUrl(localPreview);
    setUploading(true);
    setProgress(10);

    try {
      const res = await api.uploadImageWithProgress(file, (pct) => setProgress(pct));
      onUploaded(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Upload failed. Please try again.');
      setPreviewUrl(null);
      onUploaded(null);
    } finally {
      setUploading(false);
    }
  };

  const clearSelection = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setProgress(0);
    setError(null);
    onUploaded(null);
    if (inputRef.current) inputRef.current.value = '';
  };

  return (
    <div className="space-y-3">
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload item photograph"
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          const f = e.dataTransfer.files?.[0];
          if (f) void handleFile(f);
        }}
        onClick={() => inputRef.current?.click()}
        className="relative rounded-2xl border-2 border-dashed border-purple-500/35 hover:border-[#C084FC]/70 bg-[#0D0B14]/80 p-6 text-center cursor-pointer transition-colors"
      >
        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void handleFile(f);
          }}
        />

        {!previewUrl ? (
          <div className="flex flex-col items-center gap-2 py-3">
            <div className="w-12 h-12 rounded-xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center">
              <UploadCloud className="w-6 h-6 text-[#C084FC]" />
            </div>
            <p className="text-sm font-medium text-[#F8FAFC]">
              Drop an item photograph here or click to browse
            </p>
            <p className="text-xs text-[#A1A1AA]">
              JPEG, PNG, or WEBP up to 5 MB • EXIF GPS &amp; camera metadata automatically stripped
            </p>
          </div>
        ) : (
          <div className="flex flex-col sm:flex-row items-center gap-4 text-left">
            <img
              src={previewUrl}
              alt="Item upload preview"
              className="w-28 h-28 object-cover rounded-xl border border-purple-500/30"
            />
            <div className="flex-1 space-y-2">
              {uploading ? (
                <>
                  <p className="text-sm font-medium text-purple-200">
                    Validating &amp; stripping EXIF metadata... {progress}%
                  </p>
                  <div className="w-full h-2 rounded-full bg-white/10 overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-[#8B5CF6] to-[#C084FC] transition-all"
                      style={{ width: `${progress}%` }}
                    />
                  </div>
                </>
              ) : uploadedImage ? (
                <>
                  <div className="flex items-center gap-1.5 text-sm font-semibold text-[#22C55E]">
                    <ShieldCheck className="w-4 h-4" />
                    <span>Image secured &amp; EXIF stripped</span>
                  </div>
                  <p className="text-xs text-[#A1A1AA] font-mono">
                    {uploadedImage.width}×{uploadedImage.height}px •{' '}
                    {(uploadedImage.size_bytes / 1024).toFixed(1)} KB • SHA256:{' '}
                    {uploadedImage.sha256.slice(0, 12)}...
                  </p>
                </>
              ) : null}
            </div>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                clearSelection();
              }}
              aria-label="Remove uploaded image"
              className="p-2 rounded-lg bg-white/5 hover:bg-red-500/20 text-[#A1A1AA] hover:text-red-300 transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 text-xs text-[#EF4444] bg-[#EF4444]/10 border border-[#EF4444]/30 rounded-xl px-3.5 py-2.5"
        >
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
};
