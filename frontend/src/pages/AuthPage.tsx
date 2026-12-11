
import React, { useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import {
  Radar,
  Mail,
  Lock,
  User,
  ArrowRight,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { GlassCard } from '../components/GlassCard';
import { MouseGlow } from '../components/MouseGlow';

type AuthMode = 'login' | 'register' | 'reset';

export const AuthPage: React.FC = () => {
  const { login, register, sendPasswordReset, authMode } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();

  const initialMode: AuthMode =
    searchParams.get('mode') === 'register' ? 'register' : 'login';

  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const redirectTo =
    (location.state as { from?: string } | null)?.from || '/dashboard';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);

    if (!email.trim() || !email.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }

    if (mode !== 'reset' && password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }

    if (mode === 'register' && displayName.trim().length < 2) {
      setError('Please enter your display name (minimum 2 characters).');
      return;
    }

    setSubmitting(true);

    try {
      if (mode === 'login') {
        await login(email.trim(), password);
        navigate(redirectTo, { replace: true });
      } else if (mode === 'register') {
        const message = await register(
          email.trim(),
          password,
          displayName.trim()
        );

        if (authMode === 'firebase') {
          setInfo(message);
          setMode('login');
          setPassword('');
        } else {
          navigate(redirectTo, { replace: true });
        }
      } else {
        const message = await sendPasswordReset(email.trim());
        setInfo(message);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Authentication failed.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#07070B] bg-cyber-grid flex items-center justify-center p-4 relative">
      <MouseGlow />

      <div className="w-full max-w-md relative z-10 space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-2.5 justify-center">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#A855F7] to-[#8B5CF6] flex items-center justify-center shadow-neon">
              <Radar className="w-5 h-5 text-white" />
            </div>

            <span className="font-display font-bold text-xl text-white">
              FINDORA <span className="text-[#C084FC]">AI</span>
            </span>
          </Link>

          <p className="text-xs text-[#A1A1AA]">
            {authMode === 'firebase'
              ? 'Secured by Firebase Authentication'
              : 'Local Development Auth Mode (Configure Firebase in .env for production)'}
          </p>
        </div>

        <GlassCard className="p-7 space-y-5">
          <div className="flex rounded-xl bg-[#0D0B14] p-1 border border-purple-500/20 text-xs font-semibold">
            {(
              [
                { id: 'login', label: 'Sign In' },
                { id: 'register', label: 'Create Account' },
                { id: 'reset', label: 'Reset Password' },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setMode(tab.id);
                  setError(null);
                  setInfo(null);
                }}
                className={`flex-1 py-2 rounded-lg transition-colors ${
                  mode === tab.id
                    ? 'bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] text-white shadow'
                    : 'text-[#A1A1AA] hover:text-white'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {mode === 'register' && (
              <div>
                <label
                  htmlFor="auth-name"
                  className="block text-xs font-medium text-[#A1A1AA] mb-1.5"
                >
                  Full Name
                </label>

                <div className="relative">
                  <User className="w-4 h-4 text-[#C084FC] absolute left-3.5 top-3" />
                  <input
                    id="auth-name"
                    type="text"
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder="Alex Rivera"
                    required
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white placeholder:text-zinc-500"
                  />
                </div>
              </div>
            )}

            <div>
              <label
                htmlFor="auth-email"
                className="block text-xs font-medium text-[#A1A1AA] mb-1.5"
              >
                Email Address
              </label>

              <div className="relative">
                <Mail className="w-4 h-4 text-[#C084FC] absolute left-3.5 top-3" />
                <input
                  id="auth-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@domain.com"
                  required
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white placeholder:text-zinc-500"
                />
              </div>
            </div>

            {mode !== 'reset' && (
              <div>
                <label
                  htmlFor="auth-password"
                  className="block text-xs font-medium text-[#A1A1AA] mb-1.5"
                >
                  Password
                </label>

                <div className="relative">
                  <Lock className="w-4 h-4 text-[#C084FC] absolute left-3.5 top-3" />
                  <input
                    id="auth-password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 8 characters"
                    required
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-[#0D0B14] border border-purple-500/25 focus:border-[#C084FC] text-sm text-white placeholder:text-zinc-500"
                  />
                </div>
              </div>
            )}

            {error && (
              <div
                role="alert"
                className="flex items-center gap-2 text-xs text-[#EF4444] bg-[#EF4444]/10 border border-[#EF4444]/30 rounded-xl px-3.5 py-2.5"
              >
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {info && (
              <div
                role="status"
                className="flex items-center gap-2 text-xs text-[#22C55E] bg-[#22C55E]/10 border border-[#22C55E]/30 rounded-xl px-3.5 py-2.5"
              >
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{info}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-gradient-to-r from-[#A855F7] to-[#8B5CF6] hover:from-[#C084FC] hover:to-[#A855F7] disabled:opacity-60 text-white text-sm font-semibold shadow-neon transition-all"
            >
              <span>
                {submitting
                  ? 'Processing...'
                  : mode === 'login'
                    ? 'Sign In to Dashboard'
                    : mode === 'register'
                      ? 'Create Verified Account'
                      : 'Send Reset Instructions'}
              </span>

              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </GlassCard>
      </div>
    </div>
  );
};
