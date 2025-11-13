export default function AnimatedBorder({ children, isActive }) {
  if (!isActive) {
    return <div className="h-full">{children}</div>;
  }

  return (
    <div className="relative h-full">
      {/* SVG overlay for animated border streaks */}
      <svg
        className="absolute inset-0 pointer-events-none z-20"
        style={{ width: '100%', height: '100%' }}
        preserveAspectRatio="none"
      >
        <defs>
          {/* Gradient for the streak */}
          <linearGradient id="streak-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" style={{ stopColor: 'rgba(6, 182, 212, 0)', stopOpacity: 0 }} />
            <stop offset="30%" style={{ stopColor: 'rgba(20, 184, 166, 0.6)', stopOpacity: 1 }} />
            <stop offset="50%" style={{ stopColor: 'rgba(255, 255, 255, 1)', stopOpacity: 1 }} />
            <stop offset="70%" style={{ stopColor: 'rgba(20, 184, 166, 0.6)', stopOpacity: 1 }} />
            <stop offset="100%" style={{ stopColor: 'rgba(6, 182, 212, 0)', stopOpacity: 0 }} />
          </linearGradient>
          
          {/* Filter for glow effect */}
          <filter id="glow">
            <feGaussianBlur stdDeviation="4" result="coloredBlur"/>
            <feMerge>
              <feMergeNode in="coloredBlur"/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>
        </defs>
        
        {/* Animated streak traveling along border */}
        <rect
          x="2"
          y="2"
          width="calc(100% - 4px)"
          height="calc(100% - 4px)"
          rx="24"
          fill="none"
          stroke="url(#streak-gradient)"
          strokeWidth="3"
          strokeDasharray="150 1200"
          filter="url(#glow)"
          className="animate-border-streak"
        />
      </svg>
      
      {children}
    </div>
  );
}
