/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        findora: {
          bg: '#07070B',
          bgSecondary: '#0D0B14',
          card: 'rgba(20, 16, 31, 0.85)',
          accent: '#A855F7',
          accentSecondary: '#8B5CF6',
          glow: '#C084FC',
          text: '#F8FAFC',
          textMuted: '#A1A1AA',
          success: '#22C55E',
          warning: '#F59E0B',
          danger: '#EF4444',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['Space Grotesk', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        neon: '0 0 24px rgba(168, 85, 247, 0.28), 0 0 60px rgba(139, 92, 246, 0.14)',
        'neon-strong': '0 0 32px rgba(192, 132, 252, 0.45)',
      },
    },
  },
  plugins: [],
};
