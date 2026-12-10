import type {
  AuthUser,
  DashboardAnalytics,
  ImageUploadResponse,
  ItemOwnerView,
  ItemPublicView,
  MatchSummary,
  NotificationListResponse,
  NotificationPreferences,
  RecoveryRequest,
  SystemStatus,
  VerificationAnswerItem,
} from '../types';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

type TokenGetter = () => Promise<string | null>;

let tokenProvider: TokenGetter = async () => null;

export function setTokenProvider(getter: TokenGetter): void {
  tokenProvider = getter;
}

export function buildApiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  const token = await tokenProvider();
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const resp = await fetch(buildApiUrl(path), {
    ...init,
    headers,
  });

  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const errBody = await resp.json();
      if (typeof errBody?.detail === 'string') {
        detail = errBody.detail;
      } else if (Array.isArray(errBody?.detail)) {
        detail = errBody.detail
          .map((d: { msg?: string }) => d?.msg || 'Validation error')
          .join('; ');
      }
    } catch {
      // keep fallback detail
    }
    throw new ApiError(detail, resp.status);
  }

  return (await resp.json()) as T;
}

export const api = {
  getSystemStatus: () => request<SystemStatus>('/api/v1/system/status'),

  registerLocal: (payload: { email: string; password: string; display_name: string }) =>
    request<{ access_token: string; user: AuthUser }>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  loginLocal: (payload: { email: string; password: string }) =>
    request<{ access_token: string; user: AuthUser }>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getMe: () => request<AuthUser>('/api/v1/auth/me'),

  updatePreferences: (prefs: NotificationPreferences) =>
    request<NotificationPreferences>('/api/v1/auth/preferences', {
      method: 'PUT',
      body: JSON.stringify(prefs),
    }),

  uploadImageWithProgress: async (
    file: File,
    onProgress: (pct: number) => void
  ): Promise<ImageUploadResponse> => {
    const token = await tokenProvider();
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', buildApiUrl('/api/v1/items/upload-image'));
      if (token) {
        xhr.setRequestHeader('Authorization', `Bearer ${token}`);
      }
      xhr.upload.onprogress = (ev) => {
        if (ev.lengthComputable) {
          onProgress(Math.round((ev.loaded / ev.total) * 100));
        }
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            resolve(JSON.parse(xhr.responseText) as ImageUploadResponse);
          } catch {
            reject(new ApiError('Invalid upload response.', xhr.status));
          }
        } else {
          let detail = `Image upload failed (${xhr.status})`;
          try {
            const parsed = JSON.parse(xhr.responseText);
            if (parsed?.detail) detail = String(parsed.detail);
          } catch {
            // ignore
          }
          reject(new ApiError(detail, xhr.status));
        }
      };
      xhr.onerror = () => reject(new ApiError('Network error during image upload.', 0));
      const formData = new FormData();
      formData.append('file', file);
      xhr.send(formData);
    });
  },

  createLostItem: (payload: Record<string, unknown>) =>
    request<ItemOwnerView>('/api/v1/items/lost', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  createFoundItem: (payload: Record<string, unknown>) =>
    request<ItemOwnerView>('/api/v1/items/found', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getMyItems: (reportType?: 'lost' | 'found') =>
    request<ItemOwnerView[]>(
      reportType ? `/api/v1/items/mine?report_type=${reportType}` : '/api/v1/items/mine'
    ),

  discoverItems: (params?: { report_type?: 'lost' | 'found'; category?: string }) => {
    const qs = new URLSearchParams();
    if (params?.report_type) qs.set('report_type', params.report_type);
    if (params?.category) qs.set('category', params.category);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<ItemPublicView[]>(`/api/v1/items/discover${suffix}`);
  },

  fetchAuthorizedImageBlobUrl: async (relativeUrl: string): Promise<string> => {
    const token = await tokenProvider();
    const resp = await fetch(buildApiUrl(relativeUrl), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) {
      throw new ApiError('Image unavailable', resp.status);
    }
    const blob = await resp.blob();
    return URL.createObjectURL(blob);
  },

  getMatches: () => request<MatchSummary[]>('/api/v1/matches'),

  runMatchScan: (itemId?: string) =>
    request<{ evaluated_pairs: number; matches: MatchSummary[]; ai_mode: string }>(
      itemId ? `/api/v1/matches/scan?item_id=${encodeURIComponent(itemId)}` : '/api/v1/matches/scan',
      { method: 'POST' }
    ),

  getRecoveryRequests: () => request<RecoveryRequest[]>('/api/v1/recovery'),

  createRecoveryRequest: (payload: {
    match_id: string;
    answers: VerificationAnswerItem[];
    claimant_note?: string;
  }) =>
    request<RecoveryRequest>('/api/v1/recovery', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  decideRecoveryRequest: (
    requestId: string,
    payload: {
      decision: 'approve' | 'reject';
      reviewer_note: string;
      handover_instructions?: string;
    }
  ) =>
    request<RecoveryRequest>(`/api/v1/recovery/${requestId}/decision`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  completeRecovery: (requestId: string) =>
    request<RecoveryRequest>(`/api/v1/recovery/${requestId}/complete`, {
      method: 'POST',
    }),

  getNotifications: () => request<NotificationListResponse>('/api/v1/notifications'),

  markNotificationRead: (notificationId: string) =>
    request(`/api/v1/notifications/${notificationId}/read`, { method: 'POST' }),

  markAllNotificationsRead: () =>
    request<{ marked_read: number }>('/api/v1/notifications/read-all', { method: 'POST' }),

  getDashboardAnalytics: () => request<DashboardAnalytics>('/api/v1/dashboard/analytics'),
};
