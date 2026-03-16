import { useEffect } from "react";
import { useChat } from "../hooks/useChat";
import { useSpeechRecognition } from "../hooks/useSpeechRecognition";
import { useSpeechSynthesis } from "../hooks/useSpeechSynthesis";
import { Header } from "./Header";
import { MessageList } from "./MessageList";
import { ChatInput } from "./ChatInput";

export function ChatContainer() {
  const { messages, isLoading, sendMessage, clearChat } = useChat();
  const speech = useSpeechRecognition();
  const tts = useSpeechSynthesis();

  // Auto-speak new assistant messages when enabled
  useEffect(() => {
    if (!tts.autoSpeak || messages.length === 0) return;
    const last = messages[messages.length - 1];
    if (last.role === "assistant" && last.content && !isLoading) {
      tts.speak(last.content);
    }
  }, [isLoading]); // eslint-disable-line react-hooks/exhaustive-deps

  // Handle suggestion chip clicks
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      const target = e.target as HTMLElement;
      if (target.classList.contains("suggestion-chip")) {
        const query = target.getAttribute("data-query");
        if (query) sendMessage(query);
      }
    };
    document.addEventListener("click", handler);
    return () => document.removeEventListener("click", handler);
  }, [sendMessage]);

  return (
    <div className="chat-container">
      <Header
        autoSpeak={tts.autoSpeak}
        isSpeechSupported={tts.isSupported}
        onToggleAutoSpeak={tts.toggleAutoSpeak}
        onClearChat={() => {
          clearChat();
          tts.cancel();
        }}
      />
      <MessageList
        messages={messages}
        onSpeak={tts.speak}
        onFollowupClick={(q) => {
          tts.cancel();
          sendMessage(q);
        }}
        isSpeechSupported={tts.isSupported}
      />
      <ChatInput
        onSend={(msg) => {
          tts.cancel();
          sendMessage(msg);
        }}
        isLoading={isLoading}
        isListening={speech.isListening}
        interimTranscript={speech.interimTranscript}
        transcript={speech.transcript}
        isSpeechSupported={speech.isSupported}
        onStartListening={speech.startListening}
        onStopListening={speech.stopListening}
      />
    </div>
  );
}
