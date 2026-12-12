import React, { useMemo } from "react";
import type { ServiceEdge, ServiceNode } from "../types";

interface ServiceGraphProps {
  services: ServiceNode[];
  edges: ServiceEdge[];
  highlightedServices: Set<string>;
  selectedService: string | null;
  onSelectService: (name: string) => void;
}

const NODE_POSITIONS: Record<string, { x: number; y: number }> = {
  "api-gateway": { x: 110, y: 250 },
  "auth-service": { x: 340, y: 75 },
  "checkout-service": { x: 340, y: 195 },
  "order-service": { x: 340, y: 325 },
  "recommendation-engine": { x: 340, y: 445 },
  "payment-service": { x: 600, y: 120 },
  "inventory-service": { x: 600, y: 245 },
  "orders-db": { x: 600, y: 350 },
  "event-bus": { x: 600, y: 455 },
  "fraud-check-service": { x: 860, y: 70 },
  "ledger-db": { x: 860, y: 170 },
  "analytics-worker": { x: 860, y: 390 },
  "notification-service": { x: 860, y: 495 },
  "smtp-relay-adapter": { x: 1090, y: 495 },
};

export const ServiceGraph: React.FC<ServiceGraphProps> = ({
  services,
  edges,
  highlightedServices,
  selectedService,
  onSelectService,
}) => {
  const positions = useMemo(() => {
    const map: Record<string, { x: number; y: number }> = {};
    services.forEach((svc, idx) => {
      if (NODE_POSITIONS[svc.name]) {
        map[svc.name] = NODE_POSITIONS[svc.name];
      } else {
        map[svc.name] = { x: 140 + (idx % 4) * 260, y: 90 + Math.floor(idx / 4) * 120 };
      }
    });
    return map;
  }, [services]);

  const hasHighlight = highlightedServices.size > 0;

  return (
    <div className="w-full overflow-x-auto rounded-2xl border border-cyan-500/15 bg-[#050b19]/90 p-3">
      <svg
        viewBox="0 0 1220 560"
        className="h-[460px] w-full min-w-[820px]"
        role="img"
        aria-label="Service dependency map"
      >
        <defs>
          <marker
            id="arrow-normal"
            viewBox="0 0 10 10"
            refX="9"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" fillOpacity="0.55" />
          </marker>
          <marker
            id="arrow-degraded"
            viewBox="0 0 10 10"
            refX="9"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#fb7185" />
          </marker>
          <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
            <path d="M 32 0 L 0 0 0 32" fill="none" stroke="rgba(56,189,248,0.05)" strokeWidth="1" />
          </pattern>
        </defs>

        <rect width="1220" height="560" fill="url(#grid)" rx="12" />

        {/* Tier Column Labels */}
        {[
          { x: 110, label: "EDGE" },
          { x: 340, label: "CORE APIS" },
          { x: 600, label: "DOMAIN / DATA" },
          { x: 860, label: "DOWNSTREAM / ASYNC" },
          { x: 1090, label: "EXTERNAL ADAPTER" },
        ].map((col) => (
          <text
            key={col.label}
            x={col.x}
            y={26}
            textAnchor="middle"
            className="fill-slate-500 font-mono text-[10px] tracking-widest"
          >
            {col.label}
          </text>
        ))}

        {/* Edges */}
        {edges.map((edge, idx) => {
          const from = positions[edge.source];
          const to = positions[edge.target];
          if (!from || !to) return null;

          const bothHighlighted =
            hasHighlight &&
            highlightedServices.has(edge.source) &&
            highlightedServices.has(edge.target);
          const dimmed = hasHighlight && !bothHighlighted;

          const x1 = from.x + 82;
          const y1 = from.y;
          const x2 = to.x - 86;
          const y2 = to.y;
          const cx = (x1 + x2) / 2;

          const strokeColor = bothHighlighted
            ? "#22d3ee"
            : edge.degraded
            ? "#fb7185"
            : "#38bdf8";

          return (
            <g key={`${edge.source}-${edge.target}-${idx}`} opacity={dimmed ? 0.18 : 0.9}>
              <path
                d={`M ${x1} ${y1} C ${cx} ${y1}, ${cx} ${y2}, ${x2} ${y2}`}
                fill="none"
                stroke={strokeColor}
                strokeWidth={bothHighlighted ? 2.8 : edge.degraded ? 2 : 1.4}
                strokeDasharray={edge.degraded && !bothHighlighted ? "5 4" : undefined}
                markerEnd={edge.degraded && !bothHighlighted ? "url(#arrow-degraded)" : "url(#arrow-normal)"}
              />
              <text
                x={cx}
                y={(y1 + y2) / 2 - 5}
                textAnchor="middle"
                className="fill-slate-400 font-mono text-[9px]"
              >
                {edge.protocol}
              </text>
            </g>
          );
        })}

        {/* Service Nodes */}
        {services.map((svc) => {
          const pos = positions[svc.name];
          if (!pos) return null;

          const isSelected = selectedService === svc.name;
          const isHighlighted = highlightedServices.has(svc.name);
          const dimmed = hasHighlight && !isHighlighted;

          const borderColor = isSelected
            ? "#22d3ee"
            : isHighlighted
            ? "#38bdf8"
            : svc.health === "critical"
            ? "#f43f5e"
            : svc.health === "degraded"
            ? "#f59e0b"
            : "#10b981";

          const dotColor =
            svc.health === "critical"
              ? "#fb7185"
              : svc.health === "degraded"
              ? "#fbbf24"
              : "#34d399";

          return (
            <g
              key={svc.name}
              transform={`translate(${pos.x - 82}, ${pos.y - 28})`}
              onClick={() => onSelectService(svc.name)}
              className="cursor-pointer transition-opacity"
              opacity={dimmed ? 0.3 : 1}
            >
              {(isSelected || isHighlighted) && (
                <rect
                  x={-4}
                  y={-4}
                  width={172}
                  height={64}
                  rx={14}
                  fill="none"
                  stroke="#22d3ee"
                  strokeOpacity={0.35}
                  strokeWidth={2}
                />
              )}
              <rect
                width={164}
                height={56}
                rx={11}
                fill="#0b152c"
                stroke={borderColor}
                strokeWidth={isSelected ? 2.2 : 1.4}
              />
              <circle cx={14} cy={18} r={4.5} fill={dotColor} />
              <text x={25} y={21} className="fill-slate-100 font-mono text-[11px] font-semibold">
                {svc.name.length > 18 ? `${svc.name.slice(0, 17)}…` : svc.name}
              </text>
              <text x={14} y={40} className="fill-slate-400 font-mono text-[9.5px]">
                p99 {svc.latency_p99_ms}ms · err {svc.error_rate_pct}%
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
};
