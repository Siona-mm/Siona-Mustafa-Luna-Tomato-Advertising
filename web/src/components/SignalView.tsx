import { useCanvas } from '../useCanvas';
import { drawBrackets, paintStates } from '../canvasUtils';
import { errorBins } from '../analysis';
import type { Stats } from '../analysis';
import { C, FONT } from '../theme';
import type { Solution } from '../types';

export type ViewMode = 'signal' | 'coverage' | 'errors';

const TABS: { mode: ViewMode; label: string }[] = [
  { mode: 'signal', label: 'signal.view' },
  { mode: 'coverage', label: 'coverage.view' },
  { mode: 'errors', label: 'errors.view' },
];

interface Row {
  label: string;
  color: (i: number) => string | null;
}

interface Props {
  solution: Solution;
  target: Uint8Array;
  cover: Int16Array;
  stats: Stats;
  hover: number | null;
  mode: ViewMode;
  onMode: (m: ViewMode) => void;
}

export function SignalView({ solution, target, cover, stats, hover, mode, onMode }: Props) {
  const canvasRef = useCanvas((ctx, w, h) => {
    const n = solution.n;
    const pad = 12;
    drawBrackets(ctx, pad, pad, w - pad * 2, h - pad * 2, 12, C.border);

    ctx.font = `9px ${FONT}`;
    ctx.textBaseline = 'middle';
    ctx.fillStyle = C.muted;
    ctx.textAlign = 'left';
    ctx.fillText(`${n} SAMPLES`, pad + 10, pad + 12);
    ctx.textAlign = 'right';
    const allowed = Math.floor(solution.limit * n);
    ctx.fillText(`${stats.wrong} WRONG / ${allowed} ALLOWED`, w - pad - 10, pad + 12);
    ctx.textAlign = 'left';

    const L = 92;
    const R = 24;
    const top = 38;
    const axisH = 30;
    const gap = 10;
    const pw = Math.max(10, w - L - R);
    const sx = (i: number) => L + (i / n) * pw;

    const targetRow: Row = { label: 'TARGET', color: (i) => (target[i] === 1 ? C.bar : null) };
    const isHover = new Uint8Array(n);
    if (hover !== null) {
      for (const [a, b] of solution.craft[hover].runs) {
        for (let i = a; i < b; i++) isHover[i] = 1;
      }
    }
    const selectedRow: Row = { label: 'SELECTED', color: (i) => (isHover[i] === 1 ? C.white : null) };

    let rows: Row[];
    if (mode === 'signal') {
      rows = [
        targetRow,
        { label: 'SIGNAL', color: (i) => (cover[i] > 0 ? (target[i] === 1 ? C.ok : C.bad) : null) },
        { label: 'MISSING', color: (i) => (target[i] === 1 && cover[i] === 0 ? C.missing : null) },
        selectedRow,
      ];
    } else if (mode === 'coverage') {
      rows = [
        targetRow,
        {
          label: 'COVERAGE',
          color: (i) => (cover[i] === 0 ? null : cover[i] === 1 ? C.ok : cover[i] === 2 ? '#8fe3f8' : C.white),
        },
        { label: 'OVERLAP', color: (i) => (cover[i] > 1 ? C.white : null) },
        selectedRow,
      ];
    } else {
      rows = [
        { label: 'MISSING', color: (i) => (target[i] === 1 && cover[i] === 0 ? C.missing : null) },
        { label: 'EXTRA', color: (i) => (target[i] === 0 && cover[i] > 0 ? C.bad : null) },
      ];
    }

    const histH = mode === 'errors' ? Math.max(40, (h - top - axisH - pad) * 0.4) : 0;
    const availRows = h - top - axisH - pad - histH;
    const rh = Math.max(14, Math.min(84, (availRows - gap * (rows.length - 1)) / rows.length));

    rows.forEach((row, r) => {
      const y = top + r * (rh + gap);
      ctx.fillStyle = C.muted;
      ctx.textAlign = 'left';
      ctx.fillText(row.label, pad + 6, y + rh / 2);
      ctx.fillStyle = C.slot;
      ctx.fillRect(L, y, pw, rh);
      paintStates(ctx, L, pw, n, y, rh, row.color);
    });
    const rowsBottom = top + rows.length * (rh + gap) - gap;

    if (mode !== 'errors' && hover !== null) {
      ctx.fillStyle = 'rgba(255,255,255,0.10)';
      for (const [a, b] of solution.craft[hover].runs) {
        ctx.fillRect(sx(a), top, Math.max(1, sx(b) - sx(a)), rowsBottom - top);
      }
    }

    let baseY = rowsBottom;
    if (mode === 'errors') {
      const bins = errorBins(solution, target, cover);
      const maxV = Math.max(1, ...bins);
      const hy = rowsBottom + 22;
      const hh = Math.max(20, h - pad - axisH - hy);
      ctx.fillStyle = C.muted;
      ctx.textAlign = 'left';
      ctx.fillText('ERRORS PER DAY', pad + 6, hy + 8);
      const bw = pw / bins.length;
      bins.forEach((v, i) => {
        const bh = (v / maxV) * hh;
        ctx.fillStyle = v > 0 ? C.bad : C.slot;
        ctx.fillRect(L + i * bw + 1, hy + hh - Math.max(bh, 1), Math.max(1, bw - 2), Math.max(bh, 1));
      });
      baseY = hy + hh;
    }

    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    for (let d = 0; d <= solution.days; d += 4) {
      const x = L + (d / solution.days) * pw;
      ctx.fillStyle = C.dim;
      ctx.fillRect(x, baseY + 6, 1, 5);
      ctx.fillStyle = C.muted;
      ctx.fillText(String(d), x, baseY + 14);
    }
    ctx.textAlign = 'left';
    ctx.fillText('DAYS', pad + 6, baseY + 14);
  });

  return (
    <>
      <canvas ref={canvasRef} />
      <div className="dyn-tabs">
        {TABS.map((t) => (
          <button
            type="button"
            key={t.mode}
            className={'dyn-tab' + (mode === t.mode ? ' active' : '')}
            onClick={() => onMode(t.mode)}
          >
            {t.label}
          </button>
        ))}
      </div>
    </>
  );
}
