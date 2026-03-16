import { useState, useCallback, useRef } from "react";
import type { ChatMessage, SourceReference } from "../types/chat";
import { streamChat } from "../services/api";

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const conversationId = useRef("");
  const streamingRef = useRef("");

  const sendMessage = useCallback(async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text.trim(),
      timestamp: new Date(),
    };

    const assistantMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: "",
      sources: [],
      followups: [],
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage, assistantMessage]);
    setIsLoading(true);
    streamingRef.current = assistantMessage.id;

    await streamChat(
      text.trim(),
      conversationId.current,
      // onToken
      (token) => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessage.id
              ? { ...msg, content: msg.content + token }
              : msg
          )
        );
      },
      // onSources
      (sources: SourceReference[]) => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessage.id ? { ...msg, sources } : msg
          )
        );
      },
      // onFollowups
      (followups: string[]) => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessage.id ? { ...msg, followups } : msg
          )
        );
      },
      // onDone
      (convId) => {
        conversationId.current = convId;
        setIsLoading(false);
        streamingRef.current = "";
      },
      // onError
      (error) => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessage.id
              ? { ...msg, content: `Error: ${error}. Please try again.` }
              : msg
          )
        );
        setIsLoading(false);
        streamingRef.current = "";
      }
    );
  }, [isLoading]);

  const clearChat = useCallback(() => {
    setMessages([]);
    conversationId.current = "";
  }, []);

  return { messages, isLoading, sendMessage, clearChat };
}
