export interface SessionCreateRequest {
  personaId: string;
  mode: "VOICE_ONLY" | "VOICE_VISUAL";
}

export interface TransportCredentials {
  roomUrl: string;
  token: string;
  expiresAt: string;
}

export interface PersonaSummary {
  personaId: string;
  code: string;
  displayName: string;
}

export interface SessionResponse {
  sessionId: string;
  status: "ACTIVE" | "COMPLETED" | "CANCELLED" | "TIMEOUT";
  persona: PersonaSummary;
  transport: TransportCredentials;
  language: "VI" | "EN";
  emotion: "NEUTRAL" | "CALM" | "ANXIOUS" | "EXCITED" | "SAD" | "CUSTOM";
  createdAt: string;
}

const API_BASE_URL = process.env.API_BASE_URL ?? "https://api.numerologist.local";

export async function createSession(body: SessionCreateRequest, token?: string): Promise<SessionResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/sessions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`Session creation failed: ${response.status}`);
  }
  return response.json();
}
