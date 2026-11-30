import { useMemo } from 'react';
import type { MouseEvent as ReactMouseEvent } from 'react';
import { useCanvas } from '../useCanvas';
import { drawBrackets } from '../canvasUtils';
import { C, FONT } from '../theme';
import type { Craft, Solution } from '../types';

interface Props {
  solution: Solution;
  active: boolean[];
  hover: number | null;
  onHover: (k: number | null) => void;
  onToggle: (k: number) => void;
}

interface Geo {
  cx: number;
  cy: number;
  R: number;
}

function geometry(w: number, h: number): Geo {
  return { cx: w / 2, cy: h / 2 + 4, R: Math.max(20, Math.min(w, h) / 2 - 46) };
}

function marker(
  ctx: CanvasRenderingContext2D,
  family: Craft['family'],
  x: number,
  y: number,
  s: number,
  filled: boolean,
): void {
  ctx.beginPath();
  if (family === 'DRO') {
    ctx.rect(x - s, y - s, 2 * s, 2 * s);
  } else if (family === 'Lyapunov') {
    ctx.arc(x, y, s, 0, Math.PI * 2);
  } else {
    ctx.moveTo(x, y - s - 1);
    ctx.lineTo(x + s + 1, y);
    ctx.lineTo(x, y + s + 1);
    ctx.lineTo(x - s - 1, y);
    ctx.closePath();
  }
  if (filled) ctx.fill();
  else ctx.stroke();
}

export function PhaseRing({ solution, active, hover, onHover, onToggle }: Props) {
  const range = useMemo<[number, number]>(() => {
    const ps = solution.craft.map((c) => c.period_days).filter((p) => p > 0);
    return ps.length > 0 ? [Math.min(...ps), Math.max(...ps)] : [1, 1];
  }, [solution]);

  const pointOf = (c: Craft, geo: Geo) => {
    const [pmin, pmax] = range;
    const frac = pmax > pmin ? Math.log(c.period_days / pmin) / Math.log(pmax / pmin) : 0.5;
    const r = geo.R * (0.18 + 0.82 * frac);
    const ang = -Math.PI / 2 + c.phase;
    return { x: geo.cx + Math.cos(ang) * r, y: geo.cy + Math.sin(ang) * r };
  };

  const canvasRef = useCanvas((ctx, w, h) => {
    const geo = geometry(w, h);
    drawBrackets(ctx, 8, 8, w - 16, h - 16, 10, C.border);

    ctx.strokeStyle = '#1f1f1f';
    ctx.lineWidth = 1;
    for (let i = 1; i <= 4; i++) {
      ctx.beginPath();
      ctx.arc(geo.cx, geo.cy, (geo.R * i) / 4, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.strokeStyle = '#2a2a2a';
    ctx.beginPath();
    ctx.moveTo(geo.cx - geo.R, geo.cy);
    ctx.lineTo(geo.cx + geo.R, geo.cy);
    ctx.moveTo(geo.cx, geo.cy - geo.R);
    ctx.lineTo(geo.cx, geo.cy + geo.R);
    ctx.stroke();

    ctx.font = `8px ${FONT}`;
    ctx.fillStyle = C.muted;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('0', geo.cx, geo.cy - geo.R - 9);
    ctx.fillText('π/2', geo.cx + geo.R + 14, geo.cy);
    ctx.fillText('π', geo.cx, geo.cy + geo.R + 9);
    ctx.fillText('3π/2', geo.cx - geo.R - 16, geo.cy);

    solution.craft.forEach((c, k) => {
      const p = pointOf(c, geo);
      const isHover = hover === k;
      ctx.lineWidth = 1;
      if (isHover) {
        ctx.fillStyle = C.white;
        ctx.strokeStyle = C.white;
        marker(ctx, c.family, p.x, p.y, 5, true);
      } else if (active[k]) {
        ctx.fillStyle = C.bar;
        marker(ctx, c.family, p.x, p.y, 3, true);
      } else {
        ctx.strokeStyle = C.dim;
        marker(ctx, c.family, p.x, p.y, 3, false);
      }
    });

    ctx.textAlign = 'left';
    ctx.fillStyle = C.muted;
    ctx.fillText('PHASE (ANGLE) × PERIOD (RADIUS, LOG)', 16, 18);
    ctx.fillText('■ DRO   ● LYAPUNOV   ◆ AXIAL', 16, h - 16);
  });

  const nearest = (e: ReactMouseEvent<HTMLCanvasElement>): number | null => {
    const rect = e.currentTarget.getBoundingClientRect();
    const geo = geometry(rect.width, rect.height);
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    let best: number | null = null;
    let bestD = 12;
    solution.craft.forEach((c, k) => {
      const p = pointOf(c, geo);
      const d = Math.hypot(p.x - mx, p.y - my);
      if (d < bestD) {
        bestD = d;
        best = k;
      }
    });
    return best;
  };

  return (
    <canvas
      ref={canvasRef}
      style={{ cursor: hover !== null ? 'pointer' : 'default' }}
      onMouseMove={(e: ReactMouseEvent<HTMLCanvasElement>) => onHover(nearest(e))}
      onMouseLeave={() => onHover(null)}
      onClick={(e: ReactMouseEvent<HTMLCanvasElement>) => {
        const k = nearest(e);
        if (k !== null) onToggle(k);
      }}
    />
  );
}
