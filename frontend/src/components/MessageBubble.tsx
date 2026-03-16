import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessage } from "../types/chat";
import { useState } from "react";
import { MiniMascot } from "./Mascot";

interface MessageBubbleProps {
  message: ChatMessage;
  onSpeak?: (text: string) => void;
  onFollowupClick?: (question: string) => void;
  isSpeechSupported?: boolean;
  isLatest?: boolean;
}

export function MessageBubble({ message, onSpeak, onFollowupClick, isSpeechSupported, isLatest }: MessageBubbleProps) {
  const [showSources, setShowSources] = useState(false);
  const isUser = message.role === "user";

  return (
    <div className={`message ${isUser ? "message-user" : "message-assistant"}`}>
      {!isUser && (
        <div className="message-avatar">
          <MiniMascot size={28} />
        </div>
      )}
      <div className={`message-bubble ${isUser ? "bubble-user" : "bubble-assistant"}`}>
        {isUser ? (
          <p>{message.content}</p>
        ) : (
          <>
            {message.content ? (
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
            ) : (
              <div className="typing-indicator">
                <span></span><span></span><span></span>
              </div>
            )}
            <div className="message-actions">
              {isSpeechSupported && message.content && (
                <button
                  className="action-btn speak-btn"
                  onClick={() => onSpeak?.(message.content)}
                  title="Read aloud"
                >
                  &#x1f50a; Listen
                </button>
              )}
              {message.sources && message.sources.length > 0 && (
                <button
                  className="action-btn sources-btn"
                  onClick={() => setShowSources(!showSources)}
                >
                  &#x1F4CE; {showSources ? "Hide" : "Sources"} ({message.sources.length})
                </button>
              )}
            </div>
            {showSources && message.sources && (
              <div className="sources-list">
                {message.sources.map((s, i) => (
                  <div key={i} className="source-item">
                    &#x1F4C4; {s.company ? `[${s.company}] ` : ""}{s.product} &middot; {s.section} &middot; Page {s.page}
                  </div>
                ))}
              </div>
            )}
            {/* Follow-up questions - only show on the latest message */}
            {isLatest && message.followups && message.followups.length > 0 && (
              <div className="followups">
                <div className="followups-label">Dig deeper:</div>
                {message.followups.map((q, i) => (
                  <button
                    key={i}
                    className="followup-chip"
                    onClick={() => onFollowupClick?.(q)}
                    style={{ animationDelay: `${i * 0.1}s` }}
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
