import { useMemo } from 'react';
import type { Solution } from '../types';

const FAMILY: Record<string, string> = { DRO: 'DRO', Lyapunov: 'LYP', Axial: 'AXL' };

interface Props {
  solution: Solution;
  active: boolean[];
  effects: number[];
  hover: number | null;
  sortByEffect: boolean;
  onSort: (v: boolean) => void;
  onHover: (k: number | null) => void;
  onToggle: (k: number) => void;
}

export function SpacecraftTable({ solution, active, effects, hover, sortByEffect, onSort, onHover, onToggle }: Props) {
  const order = useMemo(() => {
    const idx = solution.craft.map((_, k) => k);
    if (sortByEffect) idx.sort((a, b) => effects[a] - effects[b]);
    return idx;
  }, [solution, effects, sortByEffect]);

  return (
    <div className="craft-wrap">
      <div className="craft-toolbar">
        <button type="button" className={'hud-btn' + (!sortByEffect ? ' active' : '')} onClick={() => onSort(false)}>
          SORT: ORBIT
        </button>
        <button type="button" className={'hud-btn' + (sortByEffect ? ' active' : '')} onClick={() => onSort(true)}>
          SORT: Δ
        </button>
      </div>
      <div className="craft-scroll">
        <table className="craft-table">
          <thead>
            <tr>
              <th>ON</th>
              <th>#</th>
              <th>FAM</th>
              <th>ORB</th>
              <th>DAYS</th>
              <th>PHASE</th>
              <th>BOX</th>
              <th>B/W</th>
              <th>Δ</th>
            </tr>
          </thead>
          <tbody>
            {order.map((k) => {
              const c = solution.craft[k];
              const d = effects[k];
              const cls = (active[k] ? '' : 'off ') + (hover === k ? 'hov' : '');
              return (
                <tr key={k} className={cls} onMouseEnter={() => onHover(k)} onMouseLeave={() => onHover(null)}>
                  <td>
                    <input
                      type="checkbox"
                      checked={active[k]}
                      onChange={() => onToggle(k)}
                      aria-label={`Use spacecraft ${k + 1}`}
                    />
                  </td>
                  <td>{k + 1}</td>
                  <td>{FAMILY[c.family] ?? c.family}</td>
                  <td>{c.orbit}</td>
                  <td>{c.period_days.toFixed(2)}</td>
                  <td>{c.phase.toFixed(3)}</td>
                  <td>{c.boxes}</td>
                  <td>
                    {c.black}/{c.white}
                  </td>
                  <td className={d > 0 ? 'worse' : d < 0 ? 'better' : ''}>{d > 0 ? `+${d}` : String(d)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="craft-note">Δ = change in wrong samples if the spacecraft is removed (or added back).</div>
    </div>
  );
}
