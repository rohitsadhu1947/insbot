import { useState, useRef, useEffect, type KeyboardEvent } from "react";
import { VoiceButton } from "./VoiceButton";

interface ChatInputProps {
  onSend: (message: string) => void;
  isLoading: boolean;
  isListening: boolean;
  interimTranscript: string;
  transcript: string;
  isSpeechSupported: boolean;
  onStartListening: (onFinalTranscript?: (text: string) => void) => void;
  onStopListening: () => void;
}

export function ChatInput({
  onSend,
  isLoading,
  isListening,
  interimTranscript,
  transcript,
  isSpeechSupported,
  onStartListening,
  onStopListening,
}: ChatInputProps) {
  const [input, setInput] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Update input when speech transcript changes
  useEffect(() => {
    if (transcript) {
      setInput(transcript);
    }
  }, [transcript]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || isLoading) return;
    onSend(text);
    setInput("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInput = () => {
    const el = textareaRef.current;
    if (el) {
      el.style.height = "auto";
      el.style.height = Math.min(el.scrollHeight, 120) + "px";
    }
  };

  // Start listening with auto-submit callback
  const handleStartListening = () => {
    onStartListening((finalText: string) => {
      // Auto-send the voice transcript after a brief delay so user sees it
      setTimeout(() => {
        if (finalText.trim() && !isLoading) {
          onSend(finalText.trim());
          setInput("");
        }
      }, 300);
    });
  };

  const displayValue = isListening && interimTranscript ? interimTranscript : input;

  return (
    <div className="chat-input-container">
      <div className="chat-input-wrapper">
        {isSpeechSupported && (
          <VoiceButton
            isListening={isListening}
            onStart={handleStartListening}
            onStop={onStopListening}
          />
        )}
        <textarea
          ref={textareaRef}
          className="chat-input"
          value={displayValue}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          onInput={handleInput}
          placeholder={isListening ? "Listening..." : "Ask about Axis Max Life Insurance products..."}
          rows={1}
          disabled={isLoading}
        />
        <button
          className="send-btn"
          onClick={handleSend}
          disabled={!input.trim() || isLoading}
          title="Send message"
        >
          &#x27A4;
        </button>
      </div>
    </div>
  );
}
