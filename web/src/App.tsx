import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { buildCover, buildTarget, computeEffects, computeStats } from './analysis';
import { MorseView } from './components/MorseView';
import { PhaseRing } from './components/PhaseRing';
import { SignalView } from './components/SignalView';
import type { ViewMode } from './components/SignalView';
import { SpacecraftTable } from './components/SpacecraftTable';
import { Telemetry } from './components/Telemetry';
import { Window } from './components/Window';
import { useSolution } from './useSolution';
import type { Rect, Solution, WinId } from './types';

const TOP = 42;
const PAD = 24;
const GAP = 14;
const STACK = 36;

const WIN_IDS: WinId[] = ['signal', 'telemetry', 'craft', 'ring', 'morse'];

const TITLES: Record<WinId, string> = {
  signal: 'Signal',
  telemetry: 'Telemetry',
  craft: 'Spacecraft',
  ring: 'Phase ring',
  morse: 'Message',
};

const NOTES: Record<WinId, [string, string]> = {
  signal: ['Reconstruction', 'clip(sum of trains, 0, 1)'],
  telemetry: ['Error budget', 'MSE limit 0.05'],
  craft: ['Spacecraft list', 'orbit / phase / boxes'],
  ring: ['Phase ring', 'angle = phase'],
  morse: ['Target', 'Morse code'],
};

const MOBILE_HEIGHT: Record<WinId, number> = {
  signal: 360,
  telemetry: 400,
  craft: 520,
  ring: 360,
  morse: 480,
};

interface WinState {
  rect: Rect;
  z: number;
}

type Wins = Record<WinId, WinState>;

function layout(vw: number, vh: number): Record<WinId, Rect> {
  const usableH = Math.max(vh - TOP - PAD, 640);
  const leftW = Math.max(480, Math.round(vw * 0.46));
  const midW = Math.max(320, Math.round(vw * 0.25));
  const rightW = Math.max(220, vw - PAD * 2 - leftW - midW - GAP * 2);
  const x1 = PAD;
  const x2 = x1 + leftW + GAP;
  const x3 = x2 + midW + GAP;
  const sigH = Math.round(usableH * 0.6);
  const ringH = Math.min(rightW, 320);
  return {
    signal: { x: x1, y: TOP, w: leftW, h: sigH },
    telemetry: { x: x1, y: TOP + sigH + STACK, w: leftW, h: usableH - sigH - STACK },
    craft: { x: x2, y: TOP, w: midW, h: usableH },
    ring: { x: x3, y: TOP, w: rightW, h: ringH },
    morse: { x: x3, y: TOP + ringH + STACK, w: rightW, h: usableH - ringH - STACK },
  };
}

function initialWins(): Wins {
  const rects = layout(window.innerWidth, window.innerHeight);
  const wins = {} as Wins;
  WIN_IDS.forEach((id, i) => {
    wins[id] = { rect: rects[id], z: 10 + i };
  });
  return wins;
}

function Boot({ title, detail }: { title: string; detail?: string }) {
  return (
    <div id="desktop">
      <div className="boot">
        <div className="boot-title">{title}</div>
        {detail ? <div className="boot-detail">{detail}</div> : null}
      </div>
    </div>
  );
}

function Desk({ solution }: { solution: Solution }) {
  const zRef = useRef(40);
  const [wins, setWins] = useState<Wins>(initialWins);
  const [focused, setFocused] = useState<WinId>('signal');
  const [active, setActive] = useState<boolean[]>(() => solution.craft.map(() => true));
  const [hover, setHover] = useState<number | null>(null);
  const [mode, setMode] = useState<ViewMode>('signal');
  const [sortByEffect, setSortByEffect] = useState(false);

  const target = useMemo(() => buildTarget(solution), [solution]);
  const cover = useMemo(() => buildCover(solution, active), [solution, active]);
  const stats = useMemo(() => computeStats(target, cover), [target, cover]);
  const effects = useMemo(() => computeEffects(solution, active, target, cover), [solution, active, target, cover]);
  const used = active.filter(Boolean).length;

  const focus = useCallback((id: WinId) => {
    zRef.current += 1;
    const z = zRef.current;
    setWins((prev) => ({ ...prev, [id]: { ...prev[id], z } }));
    setFocused(id);
  }, []);

  const move = useCallback((id: WinId, x: number, y: number) => {
    setWins((prev) => ({
      ...prev,
      [id]: { ...prev[id], rect: { ...prev[id].rect, x: Math.max(0, x), y: Math.max(0, y) } },
    }));
  }, []);

  useEffect(() => {
    const onResize = () => {
      const rects = layout(window.innerWidth, window.innerHeight);
      setWins((prev) => {
        const next = { ...prev };
        WIN_IDS.forEach((id) => {
          next[id] = { ...prev[id], rect: rects[id] };
        });
        return next;
      });
    };
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  const toggle = useCallback((k: number) => {
    setActive((prev) => prev.map((v, i) => (i === k ? !v : v)));
  }, []);

  const setAll = (v: boolean) => setActive(solution.craft.map(() => v));

  const removeLeast = () => {
    let best = -1;
    let bestD = Infinity;
    active.forEach((on, k) => {
      if (on && effects[k] < bestD) {
        bestD = effects[k];
        best = k;
      }
    });
    if (best >= 0) toggle(best);
  };

  const win = (id: WinId) => ({
    id,
    title: TITLES[id],
    rect: wins[id].rect,
    z: wins[id].z,
    active: focused === id,
    mobileHeight: MOBILE_HEIGHT[id],
    onFocus: focus,
    onMove: move,
  });

  return (
    <div id="desktop">
      {WIN_IDS.map((id) => (
        <div key={id} className="annotation" style={{ left: wins[id].rect.x, top: wins[id].rect.y - 32 }}>
          <div className="ann-title">{NOTES[id][0]}</div>
          <div className="ann-sub">{NOTES[id][1]}</div>
        </div>
      ))}

      <Window {...win('signal')}>
        <SignalView
          solution={solution}
          target={target}
          cover={cover}
          stats={stats}
          hover={hover}
          mode={mode}
          onMode={setMode}
        />
      </Window>

      <Window {...win('telemetry')}>
        <Telemetry
          solution={solution}
          stats={stats}
          used={used}
          onAll={() => setAll(true)}
          onNone={() => setAll(false)}
          onLeast={removeLeast}
        />
      </Window>

      <Window {...win('craft')}>
        <SpacecraftTable
          solution={solution}
          active={active}
          effects={effects}
          hover={hover}
          sortByEffect={sortByEffect}
          onSort={setSortByEffect}
          onHover={setHover}
          onToggle={toggle}
        />
      </Window>

      <Window {...win('ring')}>
        <PhaseRing solution={solution} active={active} hover={hover} onHover={setHover} onToggle={toggle} />
      </Window>

      <Window {...win('morse')}>
        <MorseView solution={solution} />
      </Window>

      <div className="hud-status">SYS.LUNA_TOMATO // DRAG TITLEBARS TO REPOSITION // CLICK A SPACECRAFT TO TOGGLE IT</div>
    </div>
  );
}

export default function App() {
  const state = useSolution();
  if (state.status === 'loading') return <Boot title="LOADING SIGNAL" />;
  if (state.status === 'error') {
    return (
      <Boot
        title="NO SIGNAL FILE"
        detail={`Could not load solution.json (${state.message}). Run "python export_solution.py" in the project root, then reload.`}
      />
    );
  }
  return <Desk solution={state.solution} />;
}
