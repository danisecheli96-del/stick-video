import React from 'react';
import {AbsoluteFill, Audio, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Look, Stick} from './Stick';

export type Word = {w: string; s: number; e: number}; // seconds from the start of the line
export type Pop = {at: number; end: number; text: string; emoji?: string; kind?: 'card' | 'big' | 'stamp'};
export type Line = {i: number; host: string; text: string; audio: string; from: number; dur: number; words: Word[]};
export type Host = {id: string; name: string; look: Look};
export type Episode = {
  fps: number; width: number; height: number; total: number;
  colors: {bg: string; ink: string; accent: string; card: string};
  hosts: Host[];
  lines: Line[];
  pops: Pop[];
  music: {src: string; volume: number} | null;
  captions: boolean;
};

const FONT = "'Trebuchet MS', 'Segoe UI', Arial, sans-serif";

export const Video: React.FC<{ep: Episode}> = ({ep}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const vertical = height > width;
  const line = ep.lines.find((l) => frame >= l.from && frame < l.from + l.dur) ?? ep.lines[ep.lines.length - 1];
  const t = (frame - line.from) / fps; // seconds into the current line
  const word = line.words.findIndex((w) => t >= w.s && t <= w.e + 0.04);
  const talking = word >= 0;
  // last word already started: the caption keeps showing it after the voice stops
  let shown = -1;
  line.words.forEach((w, k) => { if (t >= w.s) shown = k; });

  // host positions: one host in the middle, two hosts left and right
  const n = ep.hosts.length;
  const scale = vertical ? 1.9 : 1.5;
  const baseY = vertical ? height * 0.86 : height * 0.95;
  // wide with one host: the host stands left, the caption takes the right (a centred host sat under the caption)
  const xs = n === 1 ? [vertical ? width / 2 : width * 0.2] : vertical ? [width * 0.27, width * 0.73] : [width * 0.17, width * 0.83];

  const active = ep.pops.filter((p) => frame >= p.at && frame < p.end);

  return (
    <AbsoluteFill style={{background: ep.colors.bg, fontFamily: FONT}}>
      {ep.music && <Audio src={staticFile(ep.music.src)} volume={ep.music.volume} loop />}
      {ep.lines.map((l) => (
        <Sequence key={l.i} from={l.from} durationInFrames={l.dur}>
          <Audio src={staticFile(l.audio)} />
        </Sequence>
      ))}

      {/* floor line */}
      <div style={{position: 'absolute', left: width * 0.05, right: width * 0.05, top: baseY, height: 8, borderRadius: 4, background: ep.colors.ink, opacity: 0.15}} />

      {ep.hosts.map((h, k) => {
        const speaking = h.id === line.host;
        const mouth = speaking && talking ? 0.4 + 0.6 * Math.abs(Math.sin(frame * 0.9)) : 0;
        const swing = speaking ? Math.sin(frame / 7) * (talking ? 1 : 0.3) : Math.sin(frame / 40) * 0.15;
        const bob = speaking && talking ? Math.abs(Math.sin(frame / 5)) * 6 : 0;
        const blink = (frame + k * 37) % 110 < 4;
        const wave = frame < fps * 0.9 ? interpolate(frame, [0, fps * 0.45, fps * 0.9], [0, 1, 0], {extrapolateRight: 'clamp'}) : 0;
        const w = 200 * scale, hgt = 400 * scale;
        return (
          <div key={h.id} style={{position: 'absolute', left: xs[k] - w / 2, top: baseY - hgt - bob + 10}}>
            <Stick look={{...h.look, scale}} talk={mouth} swing={swing} blink={blink} wave={wave} />
            <div style={{
              textAlign: 'center', marginTop: 8, fontSize: vertical ? 34 : 28, fontWeight: 800,
              color: ep.colors.ink, opacity: speaking ? 1 : 0.45,
            }}>{h.name}</div>
          </div>
        );
      })}

      {/* pop-ups: they appear on their spoken word and stay until their end */}
      <div style={{
        position: 'absolute', left: width * 0.08, right: width * 0.08, top: vertical ? height * 0.12 : height * 0.08,
        display: 'flex', flexDirection: 'column', alignItems: 'center', gap: vertical ? 34 : 22,
      }}>
        {active.slice(-3).map((p) => <PopUp key={p.at + p.text} p={p} ep={ep} vertical={vertical} />)}
      </div>

      {ep.captions && <Caption line={line} word={word} shown={shown} ep={ep} vertical={vertical} solo={n === 1} />}
    </AbsoluteFill>
  );
};

const PopUp: React.FC<{p: Pop; ep: Episode; vertical: boolean}> = ({p, ep, vertical}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: frame - p.at, fps, config: {damping: 12, stiffness: 160}});
  const kind = p.kind ?? 'card';
  const big = kind === 'big';
  const fs = (big ? 120 : 64) * (vertical ? 1 : 0.8);
  const style: React.CSSProperties = {
    transform: `scale(${s}) rotate(${kind === 'stamp' ? -6 : 0}deg)`,
    fontSize: fs, fontWeight: 900, lineHeight: 1.1, textAlign: 'center', color: ep.colors.ink,
    maxWidth: '100%', overflowWrap: 'break-word',
  };
  if (kind === 'stamp')
    return <div style={{...style, color: ep.colors.accent, border: `8px solid ${ep.colors.accent}`, borderRadius: 18, padding: '10px 28px'}}>{p.emoji} {p.text}</div>;
  if (big)
    return <div style={style}>{p.emoji && <div style={{fontSize: fs * 1.3}}>{p.emoji}</div>}{p.text}</div>;
  return (
    <div style={{...style, background: ep.colors.card, border: `6px solid ${ep.colors.ink}`, borderRadius: 26,
      padding: '18px 34px', boxShadow: `10px 10px 0 ${ep.colors.ink}`}}>
      {p.emoji && <span style={{marginRight: 18}}>{p.emoji}</span>}{p.text}
    </div>
  );
};

const Caption: React.FC<{line: Line; word: number; shown: number; ep: Episode; vertical: boolean; solo: boolean}> = ({line, word, shown, ep, vertical, solo}) => {
  const {width, height} = useVideoConfig();
  // show a window of up to 6 words around the one being spoken
  const per = 6;
  if (shown < 0) return null;
  const start = Math.floor(shown / per) * per;
  const ws = line.words.slice(start, start + per);
  return (
    <div style={{
      position: 'absolute', left: width * (vertical ? 0.06 : solo ? 0.36 : 0.28), right: width * (vertical ? 0.06 : solo ? 0.08 : 0.28),
      top: vertical ? height * 0.36 : height * (solo ? 0.5 : 0.6), textAlign: 'center',
      fontSize: vertical ? 70 : 52, fontWeight: 900, lineHeight: 1.15, color: ep.colors.ink,
    }}>
      {ws.map((w, k) => (
        <React.Fragment key={k}>
          <span style={{color: start + k === word ? ep.colors.accent : ep.colors.ink}}>{w.w}</span>{' '}
        </React.Fragment>
      ))}
    </div>
  );
};
