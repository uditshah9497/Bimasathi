export type CallConnectionState =
  | "idle"
  | "connecting"
  | "live"
  | "reconnecting"
  | "replaying"
  | "error"
  | "ended";

export type NoisePreset = "street" | "factory" | "crowd" | "rain";

export interface TurnInsight {
  language: string;
  intent: string;
  sentiment: number;
  confidence: number;
  suggested_reply?: string;
  next_best_action?: string;
  relevant_clause?: RetrievalChunk | null;
}

export interface TranscriptEntry {
  id: string;
  speaker: "user" | "agent";
  text: string;
  isFinal: boolean;
  source: "voice" | "typed_debug";
  tsMs: number;
  interrupted?: boolean;
  insight?: TurnInsight;
}

export interface ToolCallItem {
  id: string;
  tool: string;
  args: Record<string, unknown>;
  status: "running" | "done" | "error";
  durationMs?: number;
  result?: Record<string, unknown>;
  tsMs: number;
}

export interface RetrievalChunk {
  doc_id: string;
  clause: string;
  title: string;
  category?: string;
  text: string;
  score: number;
  source_language: string;
}

export interface PendingConfirmation {
  token: string;
  action_type: string;
  summary: string;
}

export interface DamageAssessment {
  parts_affected: string[];
  severity: string;
  repair_vs_replace: string;
  estimated_amount_inr: number;
  confidence: number;
  spoken_description: string;
}

export interface EventLogEntry {
  id: string;
  type: string;
  tsMs: number;
  summary: string;
  raw: Record<string, unknown>;
}

export interface UsageTotals {
  input_audio_tokens: number;
  input_text_tokens: number;
  output_audio_tokens: number;
  output_text_tokens: number;
  total_tokens: number;
  cost_usd: number;
  cost_inr: number;
}

export interface MockSmsItem {
  sms_id: string;
  phone_masked: string;
  message: string;
  category: string;
  created_at: string;
}

export interface EmailItem {
  email_id: string;
  recipient_masked: string;
  subject: string;
  document_type: string;
  body_preview: string;
  delivery_mode: string;
  status: string;
  is_mock: number;
  created_at: string;
}

export interface CallerMemory {
  customer_id: string;
  customer_name: string;
  policy_number: string;
  dob_year: number;
  email_masked?: string;
}
