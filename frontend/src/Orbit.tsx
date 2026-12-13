import { Bitcoin } from "lucide-react";

export function Orbit() {
  const dot = (i: number) => {
    const r = 100 + ((i * 67) % 213),
      theta = i * 2.399;
    return (
      <circle
        key={i}
        cx={320 + r * Math.cos(theta)}
        cy={278 + r * Math.sin(theta) * 0.8}
        r={0.45 + (i % 5) * 0.21}
        opacity={0.15 + (i % 7) * 0.09}
        fill="#70f8ff"
      />
    );
  };
  return (
    <svg className="orbit" viewBox="0 0 640 556" aria-hidden="true">
      <defs>
        <radialGradient id="halo">
          <stop stopColor="#05cedd" stopOpacity=".35" />
          <stop offset="1" stopColor="#0aa6d3" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="edge" x1="0" y1="0" x2=".7" y2="1">
          <stop stopColor="#ceffff" />
          <stop offset=".22" stopColor="#4df7f3" />
          <stop offset=".5" stopColor="#107793" />
          <stop offset=".73" stopColor="#93fff6" />
          <stop offset="1" stopColor="#1385ad" />
        </linearGradient>
        <linearGradient id="coin" x2="1" y2="1">
          <stop stopColor="#138497" />
          <stop offset=".47" stopColor="#073b52" />
          <stop offset=".98" stopColor="#071b38" />
        </linearGradient>
        <linearGradient id="btc" x2=".5" y2="1">
          <stop stopColor="#edffff" />
          <stop offset="1" stopColor="#48ddec" />
        </linearGradient>
        <filter id="glow" x="-100%" y="-100%" width="300%" height="300%">
          <feGaussianBlur stdDeviation="5" />
        </filter>
        <pattern id="mesh" width="8" height="8" patternUnits="userSpaceOnUse">
          <circle r="1" fill="#71faff" opacity=".2" />
        </pattern>
      </defs>
      <circle cx="320" cy="278" r="290" fill="url(#halo)" />
      {Array.from({ length: 182 }, (_, i) => dot(i))}
      <g transform="translate(320 278)">
        {[153, 192, 239].map((r, i) => (
          <circle
            key={r}
            r={r}
            fill="none"
            stroke="#48d2ee"
            opacity=".32"
            strokeDasharray={["2 5", "1 3", "12 9"][i]}
          />
        ))}
        {[
          [-24, 296, 90],
          [44, 255, 135],
          [-65, 236, 158],
        ].map(([a, w, h]) => (
          <ellipse
            key={a}
            rx={w}
            ry={h}
            transform={"rotate(" + a + ")"}
            fill="none"
            stroke="#48e0ff"
            opacity=".4"
          />
        ))}
        {[
          [206, -120],
          [-132, -159],
          [-215, 102],
          [96, 199],
          [239, 14],
          [-189, -34],
          [159, 76],
          [-83, 171],
        ].map(([x, y], i) => (
          <g key={x} transform={"translate(" + x + " " + y + ")"}>
            <circle r="14" fill="#40e8ff" filter="url(#glow)" opacity=".48" />
            <circle r={i % 3 === 0 ? 9 : 5} fill="#062337" stroke="#4bf4ff" />
            <circle r={i % 3 === 0 ? 4 : 2} fill="#acffff" />
          </g>
        ))}
        <g transform="rotate(16) scale(.9 1)">
          <circle
            r="126"
            stroke="#0bbdcf"
            strokeWidth="12"
            filter="url(#glow)"
            fill="none"
          />
          {Array.from({ length: 13 }, (_, i) => (
            <circle
              key={i}
              cx={13 - i}
              r="122"
              fill="#075170"
              stroke={i % 2 ? "#57ccdf" : "#053f56"}
              strokeWidth="3"
              strokeDasharray="2 2"
            />
          ))}
          <circle
            r="122"
            fill="url(#coin)"
            stroke="url(#edge)"
            strokeWidth="6"
          />
          <circle
            r="111"
            fill="url(#mesh)"
            stroke="#4ae3ef"
            strokeWidth="5"
            strokeDasharray="1 5"
          />
          <circle r="102" fill="none" stroke="url(#edge)" />
          <Bitcoin
            x="-74"
            y="-74"
            width="148"
            height="148"
            stroke="#022235"
            strokeWidth="2.8"
          />
          <Bitcoin
            x="-77"
            y="-78"
            width="148"
            height="148"
            stroke="url(#btc)"
            strokeWidth="2.6"
          />
        </g>
        <path
          d="M-269 126 C-233 237 289 5 270 -118"
          stroke="#78faff"
          strokeOpacity=".75"
          strokeWidth="1.35"
          fill="none"
        />
      </g>
    </svg>
  );
}
