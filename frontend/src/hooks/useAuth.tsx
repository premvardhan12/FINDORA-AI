import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signOut,
  updateProfile,
} from 'firebase/auth';
import { api, setTokenProvider } from '../services/api';
import { getFirebaseAuth, isFirebaseConfigured } from '../services/firebase';
import type { AuthUser, SystemStatus } from '../types';

const LOCAL_TOKEN_STORAGE_KEY = 'findora_local_dev_token';

interface AuthContextValue {
  user: AuthUser | null;
  systemStatus: SystemStatus | null;
  loading: boolean;
  authMode: 'firebase' | 'local_dev';
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, displayName: string) => Promise<void>;
  sendPasswordReset: (email: string) => Promise<string>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [localToken, setLocalToken] = useState<string | null>(() =>
    sessionStorage.getItem(LOCAL_TOKEN_STORAGE_KEY)
  );

  const authMode: 'firebase' | 'local_dev' =
    systemStatus?.auth_backend === 'local_dev' || !isFirebaseConfigured
      ? 'local_dev'
      : 'firebase';

  useEffect(() => {
    setTokenProvider(async () => {
      const fbAuth = getFirebaseAuth();
      if (authMode === 'firebase' && fbAuth?.currentUser) {
        return fbAuth.currentUser.getIdToken();
      }
      return sessionStorage.getItem(LOCAL_TOKEN_STORAGE_KEY);
    });
  }, [authMode, localToken]);

  const refreshProfile = useCallback(async () => {
    try {
      const profile = await api.getMe();
      setUser(profile);
    } catch {
      setUser(null);
      sessionStorage.removeItem(LOCAL_TOKEN_STORAGE_KEY);
      setLocalToken(null);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const init = async () => {
      try {
        const status = await api.getSystemStatus();
        if (active) setSystemStatus(status);
      } catch {
        // Backend status check failed; keep fallback defaults
      }

      const fbAuth = getFirebaseAuth();
      if (isFirebaseConfigured && fbAuth) {
        const unsubscribe = onAuthStateChanged(fbAuth, async (fbUser) => {
          if (!active) return;
          if (fbUser) {
            setTokenProvider(() => fbUser.getIdToken());
            await refreshProfile();
          } else {
            setUser(null);
          }
          if (active) setLoading(false);
        });
        return unsubscribe;
      }

      // Local dev session restoration
      const existing = sessionStorage.getItem(LOCAL_TOKEN_STORAGE_KEY);
      if (existing) {
        setTokenProvider(async () => existing);
        await refreshProfile();
      }
      if (active) setLoading(false);
      return undefined;
    };

    let unsub: (() => void) | undefined;
    void init().then((fn) => {
      unsub = fn;
    });

    return () => {
      active = false;
      if (unsub) unsub();
    };
  }, [refreshProfile]);

  const login = async (email: string, password: string) => {
    const fbAuth = getFirebaseAuth();
    if (authMode === 'firebase' && fbAuth) {
      const cred = await signInWithEmailAndPassword(fbAuth, email, password);
      setTokenProvider(() => cred.user.getIdToken());
      const profile = await api.getMe();
      setUser(profile);
      return;
    }

    const res = await api.loginLocal({ email, password });
    sessionStorage.setItem(LOCAL_TOKEN_STORAGE_KEY, res.access_token);
    setLocalToken(res.access_token);
    setTokenProvider(async () => res.access_token);
    const profile = await api.getMe();
    setUser(profile);
  };

  const register = async (email: string, password: string, displayName: string) => {
    const fbAuth = getFirebaseAuth();
    if (authMode === 'firebase' && fbAuth) {
      const cred = await createUserWithEmailAndPassword(fbAuth, email, password);
      await updateProfile(cred.user, { displayName });
      setTokenProvider(() => cred.user.getIdToken(true));
      const profile = await api.getMe();
      setUser(profile);
      return;
    }

    const res = await api.registerLocal({ email, password, display_name: displayName });
    sessionStorage.setItem(LOCAL_TOKEN_STORAGE_KEY, res.access_token);
    setLocalToken(res.access_token);
    setTokenProvider(async () => res.access_token);
    const profile = await api.getMe();
    setUser(profile);
  };

  const sendPasswordReset = async (email: string): Promise<string> => {
    const fbAuth = getFirebaseAuth();
    if (authMode === 'firebase' && fbAuth) {
      await sendPasswordResetEmail(fbAuth, email);
      return 'Password reset instructions have been dispatched via Firebase Authentication.';
    }
    return 'Password reset emails require Firebase Authentication to be configured in .env.';
  };

  const logout = async () => {
    const fbAuth = getFirebaseAuth();
    if (authMode === 'firebase' && fbAuth) {
      await signOut(fbAuth);
    }
    sessionStorage.removeItem(LOCAL_TOKEN_STORAGE_KEY);
    setLocalToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        systemStatus,
        loading,
        authMode,
        login,
        register,
        sendPasswordReset,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
