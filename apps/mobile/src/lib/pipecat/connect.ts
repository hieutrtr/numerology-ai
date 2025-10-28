import { createPipecatClient } from "@pipecat-ai/client-js";
import { RNDailyTransport } from "@pipecat-ai/react-native-daily-transport";

export interface VoiceSessionParams {
  sessionId: string;
  roomUrl: string;
  token: string;
}

export interface VoiceSessionConnection {
  session: VoiceSessionParams;
  client: ReturnType<typeof createPipecatClient>;
}

export async function startBotAndConnect(params: VoiceSessionParams): Promise<VoiceSessionConnection> {
  const client = createPipecatClient({
    createTransport: () => new RNDailyTransport(),
  });

  await client.startBotAndConnect({
    roomUrl: params.roomUrl,
    token: params.token,
    metadata: { sessionId: params.sessionId },
  });

  return { session: params, client };
}
