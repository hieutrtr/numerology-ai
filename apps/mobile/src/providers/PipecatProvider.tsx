import React, { PropsWithChildren, useMemo } from "react";
import { PipecatClientProvider, createPipecatClient } from "@pipecat-ai/client-js";
import { RNDailyTransport } from "@pipecat-ai/react-native-daily-transport";

interface PipecatProviderProps {
  roomUrl?: string;
  token?: string;
}

export const PipecatProvider: React.FC<PropsWithChildren<PipecatProviderProps>> = ({ children }) => {
  const client = useMemo(() => {
    return createPipecatClient({
      createTransport: () => new RNDailyTransport(),
    });
  }, []);

  return <PipecatClientProvider client={client}>{children}</PipecatClientProvider>;
};
