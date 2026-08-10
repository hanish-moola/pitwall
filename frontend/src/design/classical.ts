/**
 * "Classical" design system tokens — ported from the F1 Telemetry Dashboard
 * design spec (Cormorant Garamond / Lora, warm dark & paper grounds, a
 * five-role semantic color language: cold / optimal / caution / hot / record).
 */

export type Ground = 'dark' | 'light';

export const PAL = {
  coldDeep: '#274fb0',
  cold: '#3a7bd0',
  optimal: '#3fa06a',
  caution: '#cf9a2b',
  hot: '#d6473c',
  hotDeep: '#9c2c22',
  record: '#9257c9',
};

export interface ClassicTheme {
  bg: string;
  panel: string;
  text: string;
  muted: string;
  hair: string;
  gold: string;
  track: string;
}

export const THEMES: Record<Ground, ClassicTheme> = {
  dark: {
    bg: '#191817',
    panel: '#201e1d',
    text: '#ece8e3',
    muted: '#a49f98',
    hair: 'rgba(236,232,227,0.13)',
    gold: '#e1ad66',
    track: 'rgba(236,232,227,0.10)',
  },
  light: {
    bg: '#f3f2f2',
    panel: '#faf9f9',
    text: '#201f1d',
    muted: '#6f6b66',
    hair: 'rgba(32,31,29,0.14)',
    gold: '#9a6a22',
    track: 'rgba(32,31,29,0.10)',
  },
};

function hx(h: string): [number, number, number] {
  const s = h.replace('#', '');
  return [parseInt(s.slice(0, 2), 16), parseInt(s.slice(2, 4), 16), parseInt(s.slice(4, 6), 16)];
}

function toHex(a: number[]): string {
  return '#' + a.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
}

export function lerpHex(c0: string, c1: string, t: number): string {
  const a = hx(c0);
  const b = hx(c1);
  return toHex([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]);
}

function ramp(stops: [number, string][], v: number): string {
  if (v <= stops[0][0]) return stops[0][1];
  if (v >= stops[stops.length - 1][0]) return stops[stops.length - 1][1];
  for (let i = 0; i < stops.length - 1; i++) {
    const [x0, c0] = stops[i];
    const [x1, c1] = stops[i + 1];
    if (v >= x0 && v <= x1) return lerpHex(c0, c1, (v - x0) / (x1 - x0));
  }
  return stops[stops.length - 1][1];
}

export function tempColor(t: number): string {
  return ramp(
    [
      [70, PAL.coldDeep],
      [84, PAL.cold],
      [90, PAL.optimal],
      [103, PAL.optimal],
      [109, PAL.caution],
      [117, PAL.hot],
      [130, PAL.hotDeep],
    ],
    t
  );
}

export function wearColor(w: number): string {
  return ramp(
    [
      [0, PAL.optimal],
      [45, '#7fa33f'],
      [66, PAL.caution],
      [85, '#db7a2f'],
      [100, PAL.hot],
    ],
    w
  );
}

export function brakeColor(b: number): string {
  return ramp(
    [
      [200, PAL.cold],
      [380, PAL.optimal],
      [720, PAL.optimal],
      [830, PAL.caution],
      [930, PAL.hot],
      [1000, PAL.hotDeep],
    ],
    b
  );
}

export function tempZone(t: number): 'COLD' | 'OPTIMAL' | 'HOT' {
  return t < 88 ? 'COLD' : t > 106 ? 'HOT' : 'OPTIMAL';
}

export function tint(hex: string, ground: Ground): string {
  const base = ground === 'light' ? '#eae9e9' : '#232120';
  return lerpHex(base, hex, ground === 'light' ? 0.16 : 0.2);
}

// Track names by F1 game track ID (mirrors backend/udp/constants.py TRACKS)
export const TRACK_NAMES: Record<number, string> = {
  0: 'Melbourne',
  1: 'Paul Ricard',
  2: 'Shanghai',
  3: 'Sakhir',
  4: 'Catalunya',
  5: 'Monaco',
  6: 'Montreal',
  7: 'Silverstone',
  8: 'Hockenheim',
  9: 'Hungaroring',
  10: 'Spa',
  11: 'Monza',
  12: 'Singapore',
  13: 'Suzuka',
  14: 'Abu Dhabi',
  15: 'Texas',
  16: 'Brazil',
  17: 'Austria',
  18: 'Sochi',
  19: 'Mexico',
  20: 'Baku',
  21: 'Sakhir Short',
  22: 'Silverstone Short',
  23: 'Texas Short',
  24: 'Suzuka Short',
  25: 'Hanoi',
  26: 'Zandvoort',
  27: 'Imola',
  28: 'Portimao',
  29: 'Jeddah',
  30: 'Miami',
  31: 'Las Vegas',
  32: 'Losail',
};

export function trackName(trackId: number): string {
  return TRACK_NAMES[trackId] ?? 'Unknown Circuit';
}
