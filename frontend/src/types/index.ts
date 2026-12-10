export type ItemCategory =
  | 'Electronics'
  | 'Bags'
  | 'Documents'
  | 'Clothing'
  | 'Accessories'
  | 'Books'
  | 'Keys'
  | 'Other';

export const ITEM_CATEGORIES: ItemCategory[] = [
  'Electronics',
  'Bags',
  'Documents',
  'Clothing',
  'Accessories',
  'Books',
  'Keys',
  'Other',
];

export type ReportType = 'lost' | 'found';
export type ItemStatus =
  | 'active'
  | 'matched'
  | 'verification_pending'
  | 'recovered'
  | 'archived';

export type VerificationStatus =
  | 'unrequested'
  | 'pending_review'
  | 'approved'
  | 'rejected'
  | 'completed';

export interface NotificationPreferences {
  in_app_enabled: boolean;
  email_enabled: boolean;
  match_alerts: boolean;
  recovery_alerts: boolean;
}

export interface AuthUser {
  uid: string;
  email: string;
  display_name: string;
  role: 'user' | 'moderator';
  auth_provider: 'firebase' | 'local_dev';
  notification_preferences?: NotificationPreferences;
}

export interface SystemStatus {
  service: string;
  environment: string;
  auth_backend: 'firebase' | 'local_dev';
  storage_backend: 'firestore' | 'local_dev';
  media_backend: 'firebase_storage' | 'local_dev';
  gemini_configured: boolean;
  gemini_model: string | null;
  smtp_configured: boolean;
}

export interface AIImageAnalysis {
  status: 'analyzed' | 'unconfigured' | 'failed' | 'no_image';
  model_used?: string | null;
  detected_object?: string | null;
  visual_attributes: string[];
  dominant_colors: string[];
  brand_guess?: string | null;
  condition_notes?: string | null;
  summary?: string | null;
}

export interface ImageUploadResponse {
  image_id: string;
  mime_type: string;
  width: number;
  height: number;
  size_bytes: number;
  sha256: string;
  exif_stripped: boolean;
}

export interface ItemPublicView {
  id: string;
  report_type: ReportType;
  title: string;
  category: ItemCategory;
  description: string;
  brand?: string | null;
  color: string;
  event_time: string;
  general_location: string;
  status: ItemStatus;
  created_at: string;
  is_mine: boolean;
  image_url?: string | null;
  image_restricted: boolean;
  ai_summary?: string | null;
  ai_attributes: string[];
}

export interface ItemOwnerView extends ItemPublicView {
  additional_characteristics?: string | null;
  distinguishing_features?: string | null;
  exact_storage_location?: string | null;
  ai_analysis?: AIImageAnalysis | null;
}

export interface AgentExecutionStep {
  agent_name: string;
  action: string;
  workflow_state: string;
  duration_ms: number;
  summary: string;
  timestamp: string;
}

export interface MatchSummary {
  id: string;
  lost_item_id: string;
  found_item_id: string;
  match_status: 'strong_match' | 'potential_match' | 'weak_match' | 'no_match';
  item_category: string;
  visual_similarity: 'high' | 'medium' | 'low' | 'unavailable';
  description_similarity: 'high' | 'medium' | 'low';
  location_proximity: 'high' | 'medium' | 'low';
  time_proximity: 'high' | 'medium' | 'low';
  deterministic_score: number;
  ai_raw_score?: number | null;
  confidence_score: number;
  ai_mode: 'gemini_hybrid' | 'deterministic_only';
  matching_characteristics: string[];
  differences: string[];
  reasoning: string;
  recommended_action: 'request_owner_verification' | 'review_details' | 'no_action';
  verification_questions: string[];
  verification_status: VerificationStatus;
  workflow_state: string;
  agent_trace: AgentExecutionStep[];
  lost_item?: ItemPublicView | null;
  found_item?: ItemPublicView | null;
  viewer_role: 'owner' | 'finder' | 'unknown';
  created_at: string;
  updated_at: string;
}

export interface VerificationAnswerItem {
  question: string;
  answer: string;
}

export interface RecoveryRequest {
  id: string;
  match_id: string;
  lost_item_id: string;
  found_item_id: string;
  item_title: string;
  viewer_role: 'claimant' | 'finder';
  status: VerificationStatus;
  workflow_state: string;
  questions: string[];
  answers: VerificationAnswerItem[];
  claimant_note?: string | null;
  verification_match_score?: number | null;
  ai_verification_assessment?: string | null;
  reviewer_note?: string | null;
  handover_instructions?: string | null;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  type: string;
  title: string;
  message: string;
  related_id?: string | null;
  read: boolean;
  email_dispatched: boolean;
  created_at: string;
}

export interface NotificationListResponse {
  unread_count: number;
  items: NotificationItem[];
}

export interface DashboardAnalytics {
  total_lost_reports: number;
  total_found_reports: number;
  potential_ai_matches: number;
  successfully_recovered_items: number;
  pending_verifications: number;
  average_match_confidence: number;
  recovery_rate_percent: number;
  category_breakdown: Array<{
    category: string;
    lost: number;
    found: number;
    recovered: number;
  }>;
  activity_trend: Array<{
    date: string;
    lost: number;
    found: number;
    matches: number;
  }>;
  confidence_distribution: Array<{
    band: string;
    count: number;
  }>;
  recent_reports: ItemPublicView[];
  recent_matches: MatchSummary[];
  recent_activity: Array<{
    id: string;
    title: string;
    detail: string;
    timestamp: string;
    type: string;
  }>;
  system_capabilities: Record<string, string | boolean>;
}
