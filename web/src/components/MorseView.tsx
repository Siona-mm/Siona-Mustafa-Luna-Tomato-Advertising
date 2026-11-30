import type { Solution } from '../types';

function Glyphs({ morse }: { morse: string }) {
  const words = morse.split(' / ');
  return (
    <div className="morse-glyphs">
      {words.map((word, wi) => (
        <div className="morse-word" key={wi}>
          {word.split(' ').map((letter, li) => (
            <span className="morse-letter" key={li}>
              {letter.split('').map((s, si) => (
                <i key={si} className={s === '-' ? 'dash' : 'dot'} />
              ))}
            </span>
          ))}
        </div>
      ))}
    </div>
  );
}

export function MorseView({ solution }: { solution: Solution }) {
  const allowed = Math.floor(solution.limit * solution.n);
  return (
    <div className="morse">
      <div className="tele-label">MESSAGE</div>
      <div className="morse-msg">{solution.message}</div>
      <Glyphs morse={solution.morse} />
      <div className="morse-code">{solution.morse}</div>

      <div className="tele-label" style={{ marginTop: 14 }}>
        PARAMETERS
      </div>
      <dl className="facts">
        <dt>SAMPLES</dt>
        <dd>{solution.n}</dd>
        <dt>SAMPLE STEP</dt>
        <dd>{solution.dt.toFixed(5)} D</dd>
        <dt>WINDOW</dt>
        <dd>{solution.days.toFixed(2)} D</dd>
        <dt>SYNODIC PERIOD</dt>
        <dd>{solution.synodic.toFixed(2)} D</dd>
        <dt>ON RUNS</dt>
        <dd>{solution.target_runs.length}</dd>
        <dt>ERROR LIMIT</dt>
        <dd>
          {allowed} SAMPLES (MSE {solution.limit})
        </dd>
      </dl>

      <div className="tele-label" style={{ marginTop: 14 }}>
        HOW IT WORKS
      </div>
      <ul className="notes">
        <li>Each spacecraft makes a repeating train of boxes. Its orbit sets the spacing, its phase slides the train.</li>
        <li>The signal is the sum of all trains, capped at 1.</li>
        <li>A sample is wrong when the signal and the target disagree.</li>
        <li>Hover a row or a point on the ring to see its boxes. Untick to remove it.</li>
      </ul>
    </div>
  );
}
