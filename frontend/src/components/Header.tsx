import { MiniMascot } from "./Mascot";

interface HeaderProps {
  autoSpeak: boolean;
  isSpeechSupported: boolean;
  onToggleAutoSpeak: () => void;
  onClearChat: () => void;
}

export function Header({ autoSpeak, isSpeechSupported, onToggleAutoSpeak, onClearChat }: HeaderProps) {
  return (
    <header className="header">
      <div className="header-left">
        <div className="header-logo">
          <MiniMascot size={30} />
        </div>
        <div>
          <h1>Insurance Intel</h1>
          <span className="header-subtitle">Agent Training &amp; Competitive Analysis</span>
        </div>
      </div>
      <div className="header-right">
        <div className="header-status">
          <span className="status-dot"></span>
          Online
        </div>
        {isSpeechSupported && (
          <button
            className={`icon-btn ${autoSpeak ? "active" : ""}`}
            onClick={onToggleAutoSpeak}
            title={autoSpeak ? "Auto-read responses: ON" : "Auto-read responses: OFF"}
          >
            {autoSpeak ? "\u{1F50A}" : "\u{1F507}"}
          </button>
        )}
        <button className="icon-btn" onClick={onClearChat} title="New conversation">
          +
        </button>
      </div>
    </header>
  );
}
