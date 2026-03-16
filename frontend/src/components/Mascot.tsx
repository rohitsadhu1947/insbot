interface MascotProps {
  size?: number;
  className?: string;
  animated?: boolean;
}

export function Mascot({ size = 120, className = "", animated = true }: MascotProps) {
  return (
    <div className={`mascot ${animated ? "mascot-animated" : ""} ${className}`} style={{ width: size, height: size }}>
      <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" width={size} height={size}>
        {/* Shield body */}
        <path
          d="M60 10 L100 30 L100 65 C100 90 75 110 60 115 C45 110 20 90 20 65 L20 30 Z"
          fill="url(#shieldGrad)"
          stroke="#002a52"
          strokeWidth="2"
          className="shield-body"
        />
        {/* Shield shine */}
        <path
          d="M60 14 L95 32 L95 64 C95 87 72 106 60 111"
          fill="none"
          stroke="rgba(255,255,255,0.15)"
          strokeWidth="3"
          strokeLinecap="round"
        />
        {/* Face - Eyes */}
        <ellipse cx="44" cy="58" rx="6" ry="7" fill="white" />
        <ellipse cx="76" cy="58" rx="6" ry="7" fill="white" />
        <ellipse cx="45" cy="58" rx="3.5" ry="4" fill="#002a52" className="eye-left" />
        <ellipse cx="77" cy="58" rx="3.5" ry="4" fill="#002a52" className="eye-right" />
        {/* Eye shine */}
        <circle cx="46.5" cy="56" r="1.5" fill="white" />
        <circle cx="78.5" cy="56" r="1.5" fill="white" />
        {/* Smile */}
        <path
          d="M45 72 Q60 84 75 72"
          stroke="#002a52"
          strokeWidth="2.5"
          strokeLinecap="round"
          fill="none"
          className="smile"
        />
        {/* Rosy cheeks */}
        <circle cx="36" cy="70" r="5" fill="#FFB4B4" opacity="0.5" />
        <circle cx="84" cy="70" r="5" fill="#FFB4B4" opacity="0.5" />
        {/* Gold star badge */}
        <g className="star-badge">
          <circle cx="60" cy="38" r="10" fill="#D4A843" />
          <path
            d="M60 30 L62.5 35.5 L68.5 36 L64 40 L65.5 46 L60 43 L54.5 46 L56 40 L51.5 36 L57.5 35.5 Z"
            fill="#FFF3D6"
          />
        </g>
        {/* Tiny arms waving */}
        <path
          d="M18 55 Q10 45 8 50 Q6 55 14 58"
          stroke="#003B71"
          strokeWidth="3"
          strokeLinecap="round"
          fill="none"
          className="arm-left"
        />
        <path
          d="M102 55 Q110 45 112 50 Q114 55 106 58"
          stroke="#003B71"
          strokeWidth="3"
          strokeLinecap="round"
          fill="none"
          className="arm-right"
        />
        <defs>
          <linearGradient id="shieldGrad" x1="20" y1="10" x2="100" y2="115">
            <stop offset="0%" stopColor="#0a5da8" />
            <stop offset="50%" stopColor="#003B71" />
            <stop offset="100%" stopColor="#002a52" />
          </linearGradient>
        </defs>
      </svg>
    </div>
  );
}

export function MiniMascot({ size = 32 }: { size?: number }) {
  return (
    <svg viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" width={size} height={size}>
      <path
        d="M60 10 L100 30 L100 65 C100 90 75 110 60 115 C45 110 20 90 20 65 L20 30 Z"
        fill="url(#miniGrad)"
      />
      <ellipse cx="44" cy="58" rx="6" ry="7" fill="white" />
      <ellipse cx="76" cy="58" rx="6" ry="7" fill="white" />
      <ellipse cx="45" cy="58" rx="3.5" ry="4" fill="#002a52" />
      <ellipse cx="77" cy="58" rx="3.5" ry="4" fill="#002a52" />
      <circle cx="46.5" cy="56" r="1.5" fill="white" />
      <circle cx="78.5" cy="56" r="1.5" fill="white" />
      <path d="M45 72 Q60 84 75 72" stroke="#002a52" strokeWidth="2.5" strokeLinecap="round" fill="none" />
      <circle cx="60" cy="38" r="8" fill="#D4A843" />
      <path d="M60 32 L62 36 L66.5 36.5 L63 39.5 L64 44 L60 41.5 L56 44 L57 39.5 L53.5 36.5 L58 36 Z" fill="#FFF3D6" />
      <defs>
        <linearGradient id="miniGrad" x1="20" y1="10" x2="100" y2="115">
          <stop offset="0%" stopColor="#0a5da8" />
          <stop offset="100%" stopColor="#003B71" />
        </linearGradient>
      </defs>
    </svg>
  );
}
