import React from "react";
import { Button, Text, View } from "react-native";
import { useVoiceSession } from "../hooks/useVoiceSession";

interface ConversationScreenProps {
  personaId: string;
}

export const ConversationScreen: React.FC<ConversationScreenProps> = ({ personaId }) => {
  const { activeSession, startConversation, endConversation, loading } = useVoiceSession();

  return (
    <View style={{ flex: 1, padding: 24, justifyContent: "center", alignItems: "center" }}>
      <Text style={{ fontSize: 20, marginBottom: 16 }}>Trò chuyện với Thầy</Text>
      {activeSession ? (
        <>
          <Text style={{ marginBottom: 12 }}>Session: {activeSession.sessionId}</Text>
          <Button title="Kết thúc" onPress={endConversation} />
        </>
      ) : (
        <Button title={loading ? "Đang kết nối..." : "Nhấn để nói"} onPress={() => startConversation(personaId)} />
      )}
    </View>
  );
};
