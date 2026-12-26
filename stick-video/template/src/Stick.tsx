import React from 'react';

export type Look = {
  color: string; // line colour of the figure
  fill?: string; // head fill
  hat?: 'none' | 'cap' | 'hardhat' | 'tophat' | 'beanie';
  hatColor?: string;
  glasses?: boolean;
  prop?: 'none' | 'mug' | 'phone' | 'book' | 'flower';
  propColor?: string;
  scale?: number;
};

// A plain stick figure drawn in a 200 x 400 box. Arms are always mirror-symmetric,
// so the figure never looks lopsided. `talk` 0..1 opens the mouth, `swing` -1..1 moves both arms.
export const Stick: React.FC<{look: Look; talk: number; swing: number; blink: boolean; wave?: number}> = ({
  look, talk, swing, blink, wave = 0,
}) => {
  const c = look.color;
  const sw = 9;
  const sh = {x: 100, y: 150}; // shoulders
  // arm angle from straight down, in degrees; both sides mirror each other
  const a = 38 + swing * 12 + wave * 110;
  const rad = (a * Math.PI) / 180;
  const up = 55, low = 55;
  const elbow = (side: 1 | -1) => ({x: sh.x + side * Math.sin(rad) * up, y: sh.y + Math.cos(rad) * up});
  const hand = (side: 1 | -1) => {
    const e = elbow(side);
    const r2 = ((a - 25 - wave * 40) * Math.PI) / 180;
    return {x: e.x + side * Math.sin(r2) * low, y: e.y + Math.cos(r2) * low};
  };
  const L = hand(-1), R = hand(1), eL = elbow(-1), eR = elbow(1);
  const mouthH = 4 + talk * 16;
  const hatC = look.hatColor ?? '#f5c518';
  const propC = look.propColor ?? '#e4572e';

  return (
    <svg viewBox="0 0 200 400" width={200 * (look.scale ?? 1)} height={400 * (look.scale ?? 1)} style={{overflow: 'visible'}}>
      <g stroke={c} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" fill="none">
        {/* legs */}
        <path d="M100 260 L68 385" />
        <path d="M100 260 L132 385" />
        {/* body */}
        <path d="M100 122 L100 262" />
        {/* arms */}
        <path d={`M${sh.x} ${sh.y} L${eL.x} ${eL.y} L${L.x} ${L.y}`} />
        <path d={`M${sh.x} ${sh.y} L${eR.x} ${eR.y} L${R.x} ${R.y}`} />
        {/* head */}
        <circle cx={100} cy={72} r={48} fill={look.fill ?? '#ffffff'} />
      </g>
      {/* eyes */}
      {blink ? (
        <g stroke={c} strokeWidth={5} strokeLinecap="round">
          <path d="M80 66 L90 66" />
          <path d="M110 66 L120 66" />
        </g>
      ) : (
        <g fill={c}>
          <circle cx={85} cy={66} r={6} />
          <circle cx={115} cy={66} r={6} />
        </g>
      )}
      {/* mouth */}
      <ellipse cx={100} cy={95} rx={12} ry={mouthH / 2} fill={c} />
      {look.glasses && (
        <g stroke={c} strokeWidth={4} fill="none">
          <circle cx={85} cy={66} r={13} />
          <circle cx={115} cy={66} r={13} />
          <path d="M98 66 L102 66" />
        </g>
      )}
      <Hat kind={look.hat ?? 'none'} color={hatC} ink={c} />
      <Prop kind={look.prop ?? 'none'} x={R.x} y={R.y} color={propC} ink={c} />
    </svg>
  );
};

const Hat: React.FC<{kind: string; color: string; ink: string}> = ({kind, color, ink}) => {
  const s = {stroke: ink, strokeWidth: 6, strokeLinejoin: 'round' as const};
  if (kind === 'cap')
    return (
      <g {...s} fill={color}>
        <path d="M54 50 Q100 0 146 50 Z" />
        <path d="M140 48 L178 54 L146 58 Z" />
      </g>
    );
  if (kind === 'hardhat')
    return (
      <g {...s} fill={color}>
        <path d="M58 48 Q100 -6 142 48 Z" />
        <rect x={44} y={44} width={112} height={12} rx={6} />
      </g>
    );
  if (kind === 'tophat')
    return (
      <g {...s} fill={color}>
        <rect x={68} y={-34} width={64} height={66} rx={4} />
        <rect x={46} y={28} width={108} height={12} rx={6} />
      </g>
    );
  if (kind === 'beanie')
    return (
      <g {...s} fill={color}>
        <path d="M56 50 Q100 -4 144 50 Z" />
        <circle cx={100} cy={8} r={10} />
      </g>
    );
  return null;
};

const Prop: React.FC<{kind: string; x: number; y: number; color: string; ink: string}> = ({kind, x, y, color, ink}) => {
  const s = {stroke: ink, strokeWidth: 5, strokeLinejoin: 'round' as const};
  if (kind === 'mug')
    return (
      <g {...s} fill={color}>
        <rect x={x - 4} y={y - 30} width={34} height={38} rx={5} />
        <path d={`M${x + 30} ${y - 22} q16 0 16 12 q0 12 -16 12`} fill="none" />
      </g>
    );
  if (kind === 'phone')
    return <rect {...s} fill={color} x={x - 6} y={y - 40} width={26} height={46} rx={5} />;
  if (kind === 'book')
    return <rect {...s} fill={color} x={x - 6} y={y - 36} width={42} height={34} rx={3} />;
  if (kind === 'flower')
    return (
      <g {...s}>
        <path d={`M${x + 4} ${y} L${x + 4} ${y - 44}`} fill="none" />
        <circle cx={x + 4} cy={y - 54} r={12} fill={color} />
      </g>
    );
  return null;
};
