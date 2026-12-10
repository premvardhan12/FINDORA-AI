import React, { useEffect, useState } from 'react';
import { Lock, Image as ImageIcon } from 'lucide-react';
import { api } from '../services/api';

interface ProtectedImageProps {
  imageUrl?: string | null;
  imageRestricted?: boolean;
  alt: string;
  className?: string;
}

export const ProtectedImage: React.FC<ProtectedImageProps> = ({
  imageUrl,
  imageRestricted = false,
  alt,
  className = 'w-full h-44 object-cover rounded-xl',
}) => {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [errored, setErrored] = useState(false);

  useEffect(() => {
    let active = true;
    let createdUrl: string | null = null;

    if (!imageUrl || imageRestricted) {
      setBlobUrl(null);
      return;
    }

    api
      .fetchAuthorizedImageBlobUrl(imageUrl)
      .then((url) => {
        if (!active) {
          URL.revokeObjectURL(url);
          return;
        }
        createdUrl = url;
        setBlobUrl(url);
        setErrored(false);
      })
      .catch(() => {
        if (active) setErrored(true);
      });

    return () => {
      active = false;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [imageUrl, imageRestricted]);

  if (imageRestricted) {
    return (
      <div
        className={`flex flex-col items-center justify-center bg-[#0D0B14] border border-purple-500/20 text-center p-4 ${className}`}
      >
        <Lock className="w-6 h-6 text-[#C084FC] mb-2" />
        <span className="text-xs font-medium text-[#F8FAFC]">Confidential Photo Vault</span>
        <span className="text-[11px] text-[#A1A1AA] mt-0.5">
          Revealed only after ownership verification approval
        </span>
      </div>
    );
  }

  if (!imageUrl || errored) {
    return (
      <div
        className={`flex flex-col items-center justify-center bg-[#0D0B14] border border-white/10 text-[#A1A1AA] ${className}`}
      >
        <ImageIcon className="w-6 h-6 opacity-50 mb-1" />
        <span className="text-xs">No image attached</span>
      </div>
    );
  }

  if (!blobUrl) {
    return <div className={`animate-pulse bg-purple-950/40 ${className}`} />;
  }

  return <img src={blobUrl} alt={alt} className={className} loading="lazy" />;
};
