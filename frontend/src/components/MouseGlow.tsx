import React, { useEffect, useState } from 'react';
import { useReducedMotionPref } from '../hooks/useReducedMotionPref';

export const MouseGlow: React.FC = () => {
  const reducedMotion = useReducedMotionPref();
  const [pos, setPos] = useState({ x: -500, y: -500 });
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (reducedMotion) return;
    const coarse = window.matchMedia?.('(pointer: coarse)').matches;
    if (coarse) return;

    let rafId = 0;
    const handleMove = (e: MouseEvent) => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        setPos({ x: e.clientX, y: e.clientY });
        setVisible(true);
      });
    };
    const handleLeave = () => setVisible(false);

    window.addEventListener('mousemove', handleMove, { passive: true });
    document.addEventListener('mouseleave', handleLeave);
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('mousemove', handleMove);
      document.removeEventListener('mouseleave', handleLeave);
    };
  }, [reducedMotion]);

  if (reducedMotion || !visible) return null;

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden transition-opacity duration-300"
      style={{
        background: `radial-gradient(520px circle at ${pos.x}px ${pos.y}px, rgba(168, 85, 247, 0.14), rgba(139, 92, 246, 0.05) 40%, transparent 72%)`,
      }}
    />
  );
};
