import React, { useEffect, useState } from 'react';
import { animate } from 'framer-motion';
import { useReducedMotionPref } from '../hooks/useReducedMotionPref';

interface AnimatedCounterProps {
  value: number;
  suffix?: string;
  decimals?: number;
}

export const AnimatedCounter: React.FC<AnimatedCounterProps> = ({
  value,
  suffix = '',
  decimals = 0,
}) => {
  const reducedMotion = useReducedMotionPref();
  const [display, setDisplay] = useState(value);

  useEffect(() => {
    if (reducedMotion) {
      setDisplay(value);
      return;
    }
    const controls = animate(0, value, {
      duration: 0.9,
      ease: 'easeOut',
      onUpdate: (latest) => setDisplay(latest),
    });
    return () => controls.stop();
  }, [value, reducedMotion]);

  const formatted = decimals > 0 ? display.toFixed(decimals) : Math.round(display).toLocaleString();
  return (
    <span>
      {formatted}
      {suffix}
    </span>
  );
};
