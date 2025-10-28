import { useCallback, useState } from "react";
import { startBotAndConnect, VoiceSessionConnection } from "../lib/pipecat/connect";

const API_BASE_URL = process.env.API_BASE_URL ?? "https://api.numerologist.local";

export interface ActiveSession {
  sessionId: string;
  personaId: string;
  roomUrl: string;
  token: string;
}

export function useVoiceSession() {
  const [activeSession, setActiveSession] = useState<ActiveSession | null>(null);
  const [connection, setConnection] = useState<VoiceSessionConnection | null>(null);
  const [loading, setLoading] = useState(false);

  const startConversation = useCallback(async (personaId: string) => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/sessions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ personaId, mode: "VOICE_ONLY" }),
      });
      if (!response.ok) {
        throw new Error(`Session create failed: ${response.status}`);
      }
      const data = await response.json();
      const newSession: ActiveSession = {
        sessionId: data.sessionId,
        personaId,
        roomUrl: data.transport.roomUrl,
        token: data.transport.token,
      };
      setActiveSession(newSession);
      const conn = await startBotAndConnect(newSession);
      setConnection(conn);
    } finally {
      setLoading(false);
    }
  }, []);

  const endConversation = useCallback(async () => {
    if (connection) {
      await connection.client.disconnect();
    }
    setConnection(null);
    setActiveSession(null);
  }, [connection]);

  return {
    activeSession,
    connection,
    loading,
    startConversation,
    endConversation,
  };
}
