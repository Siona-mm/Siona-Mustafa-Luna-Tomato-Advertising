import type { Stats } from '../analysis';
import { C } from '../theme';
import type { Solution } from '../types';

const SEGMENTS = 40;

interface Props {
  solution: Solution;
  stats: Stats;
  used: number;
  onAll: () => void;
  onNone: () => void;
  onLeast: () => void;
}

export function Telemetry({ solution, stats, used, onAll, onNone, onLeast }: Props) {
  const allowed = Math.floor(solution.limit * solution.n);
  const feasible = stats.mse <= solution.limit;
  const filled = Math.min(SEGMENTS, Math.ceil((stats.wrong / Math.max(1, allowed)) * SEGMENTS));

  const segColor = (i: number): string => {
    if (i >= filled) return '#262626';
    if (!feasible) return C.bad;
    return i >= SEGMENTS * 0.85 ? C.missing : C.bar;
  };

  return (
    <div className="tele">
      <div className="tele-grid">
        <div className="tele-block">
          <div className="tele-label">SPACECRAFT</div>
          <div className="tele-value">{used}</div>
          <div className="tele-sub">OF {solution.craft.length} SAVED</div>
        </div>
        <div className="tele-block">
          <div className="tele-label">MSE (LIMIT {solution.limit})</div>
          <div className="tele-value">{stats.mse.toFixed(4)}</div>
          <div className="tele-sub">{stats.wrong} WRONG SAMPLES</div>
        </div>
        <div className="tele-block">
          <div className="tele-label">STATUS</div>
          <div className="tele-value" style={{ color: feasible ? C.ok : C.bad }}>
            {feasible ? 'FEASIBLE' : 'OVER LIMIT'}
          </div>
          <div className="tele-sub">
            SAVED: {solution.official.spacecraft} SC // {solution.official.mse.toFixed(4)}
          </div>
        </div>
      </div>

      <div className="tele-caption">ERROR BUDGET {stats.wrong} / {allowed}</div>
      <div className="seg-bar" aria-label="Error budget used">
        {Array.from({ length: SEGMENTS }, (_, i) => (
          <span key={i} className="seg" style={{ background: segColor(i) }} />
        ))}
      </div>

      <div className="tele-readouts">
        <span>
          MISSING <b style={{ color: C.missing }}>{stats.missing}</b>
        </span>
        <span>
          EXTRA <b style={{ color: C.bad }}>{stats.extra}</b>
        </span>
        <span>
          SAMPLES <b>{solution.n}</b>
        </span>
        <span>
          WINDOW <b>{solution.days.toFixed(2)} D</b>
        </span>
      </div>

      <div className="tele-buttons">
        <button type="button" className="hud-btn" onClick={onAll}>
          RESTORE ALL
        </button>
        <button type="button" className="hud-btn" onClick={onNone}>
          REMOVE ALL
        </button>
        <button type="button" className="hud-btn" onClick={onLeast}>
          REMOVE LEAST USEFUL
        </button>
      </div>
    </div>
  );
}
