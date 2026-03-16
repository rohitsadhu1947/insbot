import { useEffect, useRef } from "react";
import type { ChatMessage } from "../types/chat";
import { MessageBubble } from "./MessageBubble";
import { Mascot } from "./Mascot";

interface MessageListProps {
  messages: ChatMessage[];
  onSpeak?: (text: string) => void;
  onFollowupClick?: (question: string) => void;
  isSpeechSupported?: boolean;
}

const SUGGESTIONS = [
  { icon: "\u{2694}", text: "Compare term plans: Axis vs ICICI", query: "Compare Axis Max Life and ICICI Prudential term insurance plans" },
  { icon: "\u{1F4CA}", text: "How to position SWAG vs competitors", query: "How do I position Axis SWAG plan against ICICI and HDFC guaranteed return plans?" },
  { icon: "\u{1F4B0}", text: "Compare ULIP plans across companies", query: "Compare ULIP plans across Axis Max Life, ICICI Prudential, Tata AIA and HDFC Life" },
  { icon: "\u{1F6E1}", text: "Axis term plan key features", query: "What are the key features and eligibility of Axis Max Life Smart Term Plan Plus?" },
];

export function MessageList({ messages, onSpeak, onFollowupClick, isSpeechSupported }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="message-list empty-state">
        <div className="welcome">
          <Mascot size={110} animated />
          <h2>Hi! I'm Shieldy</h2>
          <p className="welcome-tagline">Your Insurance Intelligence Assistant</p>
          <p className="welcome-desc">Compare products across Axis Max Life, ICICI Prudential, Tata AIA &amp; HDFC Life. Get competitive insights, objection handles &amp; simplified explanations.</p>
          <div className="suggestions">
            {SUGGESTIONS.map((s, i) => (
              <button
                key={i}
                className="suggestion-chip"
                data-query={s.query}
                style={{ animationDelay: `${i * 0.1}s` }}
              >
                <span className="suggestion-icon">{s.icon}</span>
                {s.text}
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  // Find the last assistant message index
  let lastAssistantIdx = -1;
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i].role === "assistant") {
      lastAssistantIdx = i;
      break;
    }
  }

  return (
    <div className="message-list">
      {messages.map((msg, idx) => (
        <MessageBubble
          key={msg.id}
          message={msg}
          onSpeak={onSpeak}
          onFollowupClick={onFollowupClick}
          isSpeechSupported={isSpeechSupported}
          isLatest={idx === lastAssistantIdx}
        />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
