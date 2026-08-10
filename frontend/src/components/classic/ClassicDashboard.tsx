/**
 * "Classical" dashboard — the editorial serif redesign.
 * Fixed 3-column layout: drive (speed/lap) · tyres · status, with a full-width
 * telemetry trace beneath. Ported from the F1 Telemetry Dashboard design spec.
 */

import { useMemo, useState } from 'react';
import type { CSSProperties } from 'react';
import {
  useSpeedRPM,
  useTyreTemps,
  useTyreWear,
  useLapTimes,
  usePosition,
  useFuel,
  useERS,
  useSession,
  useTelemetryHistory,
  formatLapTime,
  formatDeltaMs,
  formatGap,
} from '../../hooks';
import { useTelemetryStore } from '../../stores';
import {
  PAL,
  THEMES,
  tempColor,
  wearColor,
  brakeColor,
  tempZone,
  tint,
  trackName,
  type Ground,
} from '../../design/classical';
import './classic.css';

const CORNERS = ['fl', 'fr', 'rl', 'rr'] as const;
type Corner = (typeof CORNERS)[number];

function buildPath(values: number[]): string {
  const n = values.length;
  if (n < 2) return '';
  const W = 1000;
  const top = 8;
  const bot = 182;
  return values
    .map((v, i) => {
      const x = (i / (n - 1)) * W;
      const y = bot - (Math.max(0, Math.min(100, v)) / 100) * (bot - top);
      return `${i === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(' ');
}

export function ClassicDashboard() {
  const [ground, setGround] = useState<Ground>('dark');
  const theme = THEMES[ground];

  const { speed, rpm, gear, throttle, brake } = useSpeedRPM();
  const tyreTempsC = useTyreTemps();
  const tyreWearPct = useTyreWear();
  const { currentLapTime, lastLapTime, bestLapTime, currentLap } = useLapTimes();
  const { position, gapToLeader, gapAhead } = usePosition();
  const { inTank, lapsRemaining } = useFuel();
  const { percent: ersPct, deployModeName } = useERS();
  const { totalLaps, trackId } = useSession();
  const history = useTelemetryHistory();

  const telemetry = useTelemetryStore((s) => s.telemetry);
  const carStatus = useTelemetryStore((s) => s.carStatus);

  const drs = telemetry?.drs === 1;
  const drsAllowed = carStatus?.drs_allowed === 1;
  const drsText = drs ? 'DRS OPEN' : drsAllowed ? 'DRS READY' : 'DRS';
  const drsColor = drs ? PAL.optimal : drsAllowed ? theme.gold : theme.muted;

  const maxRpm = 15000;
  const shiftLights = useMemo(() => {
    const fraction = maxRpm > 0 ? rpm / maxRpm : 0;
    return Array.from({ length: 15 }, (_, i) => {
      const on = i / 15 < fraction;
      const col = i < 6 ? PAL.optimal : i < 11 ? PAL.caution : i < 13 ? PAL.hot : PAL.record;
      return on ? col : theme.track;
    });
  }, [rpm, theme.track]);

  const tyreTemps = useMemo(
    () =>
      CORNERS.map((pos: Corner) => {
        const t = Math.round(tyreTempsC[pos]);
        const color = tempColor(t);
        return { pos: pos.toUpperCase(), temp: t, color, zone: tempZone(t), tint: tint(color, ground) };
      }),
    [tyreTempsC, ground]
  );

  const tyreWear = useMemo(
    () =>
      CORNERS.map((pos: Corner) => {
        const w = Math.round(tyreWearPct[pos]);
        return { pos: pos.toUpperCase(), wear: w, color: wearColor(w) };
      }),
    [tyreWearPct]
  );
  const avgWear = tyreWear.length
    ? Math.round(tyreWear.reduce((s, w) => s + w.wear, 0) / tyreWear.length)
    : 0;

  const brakesRaw = telemetry?.brakes_temperature;
  const brakePanels = useMemo(() => {
    // brakes_temperature follows the game's [RL, RR, FL, FR] order.
    const rawIndex: Record<string, number> = { RL: 0, RR: 1, FL: 2, FR: 3 };
    return ['FL', 'FR', 'RL', 'RR'].map((pos) => {
      const temp = Math.round(brakesRaw?.[rawIndex[pos]] ?? 0);
      return { pos, temp, color: brakeColor(temp), w: Math.min(100, (temp / 1000) * 100) };
    });
  }, [brakesRaw]);

  const delta = lastLapTime > 0 && bestLapTime > 0 ? lastLapTime - bestLapTime : null;
  const isRecord = delta !== null && delta <= 0 && lastLapTime === bestLapTime;
  const deltaColor = delta === null ? theme.muted : isRecord ? PAL.record : delta < 0 ? PAL.optimal : PAL.hot;

  const throttlePct = Math.round(throttle * 100);
  const brakePct = Math.round(brake * 100);

  const trace = useMemo(() => {
    const throttleArr = history.map((p) => p.throttle * 100);
    const brakeArr = history.map((p) => p.brake * 100);
    const speedArr = history.map((p) => (p.speed / 350) * 100);
    return {
      throttlePath: buildPath(throttleArr),
      brakePath: buildPath(brakeArr),
      speedPath: buildPath(speedArr),
    };
  }, [history]);

  const cssVars = {
    '--cd-bg': theme.bg,
    '--cd-panel': theme.panel,
    '--cd-text': theme.text,
    '--cd-muted': theme.muted,
    '--cd-hair': theme.hair,
    '--cd-gold': theme.gold,
    '--cd-track': theme.track,
  } as CSSProperties;

  return (
    <div className="classic-dash" style={cssVars}>
      {/* top strip */}
      <div className="cd-toprow">
        <div className="cd-brand">F1 · Telemetry</div>
        <div className="cd-kicker">{trackId >= 0 ? trackName(trackId) : '—'}</div>
        <div className="cd-kicker">
          Lap {currentLap || '—'} / {totalLaps || '—'}
        </div>
        <div className="cd-live">
          <span className="cd-live-dot" />
          Live
          <button className="cd-ground-toggle" onClick={() => setGround(ground === 'dark' ? 'light' : 'dark')}>
            {ground === 'dark' ? 'Night' : 'Paper'}
          </button>
        </div>
      </div>

      <div className="cd-grid">
        {/* COLUMN 1 — drive */}
        <div className="cd-col">
          <div className="cd-panel">
            <div className="cd-panel-title">Speed &amp; Engine</div>
            <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between' }}>
              <div>
                <div className="cd-num" style={{ fontSize: 92, lineHeight: 0.82 }}>
                  {gear === 0 ? 'N' : gear === -1 ? 'R' : gear}
                </div>
                <div className="cd-label" style={{ marginTop: 4 }}>
                  Gear
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div className="cd-num" style={{ fontSize: 60, lineHeight: 0.9 }}>
                  {Math.round(speed)}
                </div>
                <div className="cd-label">km/h</div>
                <div style={{ marginTop: 10 }}>
                  <span
                    style={{
                      display: 'inline-block',
                      fontSize: 11,
                      letterSpacing: '0.12em',
                      padding: '3px 10px',
                      borderRadius: 3,
                      border: `1px solid ${drsColor}`,
                      color: drsColor,
                    }}
                  >
                    {drsText}
                  </span>
                </div>
              </div>
            </div>
            {/* shift lights */}
            <div style={{ display: 'flex', gap: 4, marginTop: 16 }}>
              {shiftLights.map((color, i) => (
                <span key={i} style={{ flex: 1, height: 7, borderRadius: 2, background: color }} />
              ))}
            </div>
            <div className="cd-label" style={{ fontVariantNumeric: 'tabular-nums', marginTop: 6 }}>
              {Math.round(rpm).toLocaleString()} / {maxRpm.toLocaleString()} RPM
            </div>
            {/* throttle / brake */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 9, marginTop: 16 }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <span className="cd-label">Throttle</span>
                  <span style={{ color: PAL.optimal, fontVariantNumeric: 'tabular-nums', fontSize: 11 }}>
                    {throttlePct}%
                  </span>
                </div>
                <div className="cd-bar-track">
                  <div className="cd-bar-fill" style={{ width: `${throttlePct}%`, background: PAL.optimal }} />
                </div>
              </div>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <span className="cd-label">Brake</span>
                  <span style={{ color: PAL.hot, fontVariantNumeric: 'tabular-nums', fontSize: 11 }}>
                    {brakePct}%
                  </span>
                </div>
                <div className="cd-bar-track">
                  <div className="cd-bar-fill" style={{ width: `${brakePct}%`, background: PAL.hot }} />
                </div>
              </div>
            </div>
          </div>

          <div className="cd-panel">
            <div className="cd-panel-title">Lap &amp; Delta</div>
            <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between' }}>
              <div>
                <div className="cd-label">Current</div>
                <div className="cd-num" style={{ fontSize: 44, lineHeight: 1 }}>
                  {formatLapTime(currentLapTime)}
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div className="cd-label">
                  Last vs Best {isRecord && <span style={{ color: PAL.record }}>▲ record</span>}
                </div>
                <div className="cd-num" style={{ fontSize: 44, lineHeight: 1, color: deltaColor }}>
                  {delta === null ? '—' : formatDeltaMs(delta)}
                </div>
              </div>
            </div>
            <div
              style={{
                display: 'flex',
                gap: 22,
                marginTop: 14,
                paddingTop: 12,
                borderTop: `1px solid ${theme.hair}`,
                fontVariantNumeric: 'tabular-nums',
              }}
            >
              <div>
                <div className="cd-label" style={{ fontSize: 10 }}>
                  Last
                </div>
                <div style={{ fontSize: 17 }}>{formatLapTime(lastLapTime)}</div>
              </div>
              <div>
                <div className="cd-label" style={{ fontSize: 10 }}>
                  Best
                </div>
                <div style={{ fontSize: 17, color: theme.gold }}>{formatLapTime(bestLapTime)}</div>
              </div>
            </div>
          </div>
        </div>

        {/* COLUMN 2 — tyres */}
        <div className="cd-col">
          <div className="cd-panel">
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'baseline', justifyContent: 'space-between', gap: '2px 10px', marginBottom: 12 }}>
              <div className="cd-panel-title" style={{ marginBottom: 0 }}>
                Tyre Temperatures
              </div>
              <div className="cd-label" style={{ fontSize: 10, whiteSpace: 'nowrap' }}>
                surface °C
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
              {tyreTemps.map((ty) => (
                <div
                  key={ty.pos}
                  className="cd-tyre-card"
                  style={{ borderTop: `4px solid ${ty.color}`, background: ty.tint }}
                >
                  <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'baseline', gap: '2px 8px' }}>
                    <span style={{ fontSize: 12, letterSpacing: '0.12em', color: theme.muted, whiteSpace: 'nowrap' }}>{ty.pos}</span>
                    <span style={{ fontSize: 10, letterSpacing: '0.12em', textTransform: 'uppercase', color: ty.color, whiteSpace: 'nowrap' }}>
                      {ty.zone}
                    </span>
                  </div>
                  <div className="cd-num" style={{ fontSize: 40, lineHeight: 1, color: ty.color, marginTop: 4 }}>
                    {ty.temp}°
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="cd-panel">
            <div className="cd-panel-title">Tyre Wear</div>
            <div style={{ display: 'flex', gap: 22, alignItems: 'flex-end' }}>
              <div style={{ display: 'flex', gap: 16, alignItems: 'flex-end' }}>
                {tyreWear.map((tw) => (
                  <div key={tw.pos} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
                    <div className="cd-wear-bar">
                      <div style={{ width: '100%', height: `${tw.wear}%`, background: tw.color }} />
                    </div>
                    <div className="cd-label" style={{ fontSize: 11 }}>
                      {tw.pos}
                    </div>
                    <div style={{ fontSize: 13, fontVariantNumeric: 'tabular-nums', color: tw.color }}>{tw.wear}%</div>
                  </div>
                ))}
              </div>
              <div style={{ marginLeft: 'auto', textAlign: 'right' }}>
                <div className="cd-label">Average Wear</div>
                <div className="cd-num" style={{ fontSize: 56, lineHeight: 1, color: wearColor(avgWear) }}>
                  {avgWear}%
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* COLUMN 3 — status */}
        <div className="cd-col">
          <div className="cd-panel">
            <div className="cd-panel-title">Brake Temperatures</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {brakePanels.map((bk) => (
                <div key={bk.pos} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <span style={{ width: 26, fontSize: 12, letterSpacing: '0.1em', color: theme.muted }}>{bk.pos}</span>
                  <div className="cd-bar-track" style={{ flex: 1 }}>
                    <div className="cd-bar-fill" style={{ width: `${bk.w}%`, background: bk.color }} />
                  </div>
                  <span
                    style={{ width: 64, textAlign: 'right', fontSize: 13, fontVariantNumeric: 'tabular-nums', color: bk.color }}
                  >
                    {bk.temp}°C
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="cd-panel" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16 }}>
            <div>
              <div className="cd-panel-title" style={{ marginBottom: 0 }}>
                Position
              </div>
              <div className="cd-num" style={{ fontSize: 48, lineHeight: 1, marginTop: 6 }}>
                P{position || '—'}
              </div>
              <div className="cd-label" style={{ fontVariantNumeric: 'tabular-nums', marginTop: 6, fontSize: 11 }}>
                Leader {formatGap(gapToLeader)}
              </div>
              <div className="cd-label" style={{ fontVariantNumeric: 'tabular-nums', fontSize: 11 }}>
                Ahead {formatGap(gapAhead)}
              </div>
            </div>
            <div>
              <div className="cd-panel-title" style={{ marginBottom: 0 }}>
                Fuel
              </div>
              <div className="cd-num" style={{ fontSize: 40, lineHeight: 1, marginTop: 6 }}>
                {inTank.toFixed(1)}
              </div>
              <div className="cd-label" style={{ fontSize: 11 }}>
                kg in tank
              </div>
              <div
                style={{
                  fontSize: 12,
                  marginTop: 6,
                  color: lapsRemaining >= 0 ? PAL.optimal : PAL.hot,
                  fontVariantNumeric: 'tabular-nums',
                }}
              >
                {lapsRemaining >= 0 ? '+' : ''}
                {lapsRemaining.toFixed(1)} laps
              </div>
            </div>
            <div>
              <div className="cd-panel-title" style={{ marginBottom: 0 }}>
                ERS
              </div>
              <div className="cd-num" style={{ fontSize: 40, lineHeight: 1, marginTop: 6 }}>
                {Math.round(ersPct)}%
              </div>
              <div className="cd-bar-track" style={{ height: 6, marginTop: 8 }}>
                <div
                  className="cd-bar-fill"
                  style={{ height: '100%', width: `${Math.min(100, Math.max(0, ersPct))}%`, background: PAL.optimal }}
                />
              </div>
              <div style={{ marginTop: 8 }}>
                <span
                  style={{
                    display: 'inline-block',
                    fontSize: 10,
                    letterSpacing: '0.1em',
                    textTransform: 'uppercase',
                    padding: '2px 8px',
                    borderRadius: 3,
                    border: `1px solid ${theme.gold}`,
                    color: theme.gold,
                  }}
                >
                  {deployModeName}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* trace full width */}
        <div className="cd-panel cd-full">
          <div style={{ display: 'flex', alignItems: 'center', gap: 18, marginBottom: 10 }}>
            <div className="cd-panel-title" style={{ marginBottom: 0 }}>
              Telemetry Trace — last ~5s
            </div>
            <div style={{ display: 'flex', gap: 16, marginLeft: 'auto', fontSize: 11, letterSpacing: '0.08em', textTransform: 'uppercase', color: theme.muted }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 14, height: 3, background: PAL.optimal, display: 'inline-block' }} />
                Throttle
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 14, height: 3, background: PAL.hot, display: 'inline-block' }} />
                Brake
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 14, height: 3, background: theme.gold, display: 'inline-block' }} />
                Speed
              </span>
            </div>
          </div>
          {history.length > 1 ? (
            <svg viewBox="0 0 1000 190" preserveAspectRatio="none" style={{ display: 'block', width: '100%', height: 180 }}>
              <line x1="0" y1="47" x2="1000" y2="47" stroke={theme.hair} strokeWidth="1" />
              <line x1="0" y1="95" x2="1000" y2="95" stroke={theme.hair} strokeWidth="1" />
              <line x1="0" y1="143" x2="1000" y2="143" stroke={theme.hair} strokeWidth="1" />
              <path d={trace.speedPath} fill="none" stroke={theme.gold} strokeWidth="1.4" opacity="0.65" />
              <path d={trace.brakePath} fill="none" stroke={PAL.hot} strokeWidth="2" />
              <path d={trace.throttlePath} fill="none" stroke={PAL.optimal} strokeWidth="2" />
            </svg>
          ) : (
            <div className="cd-empty">Waiting for telemetry data…</div>
          )}
        </div>
      </div>
    </div>
  );
}
