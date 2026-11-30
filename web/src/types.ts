export type Run = [number, number];

export interface Craft {
  family: 'DRO' | 'Lyapunov' | 'Axial';
  orbit: number;
  global_orbit: number;
  phase: number;
  period_days: number;
  runs: Run[];
  boxes: number;
  black: number;
  white: number;
}

export interface Solution {
  message: string;
  morse: string;
  n: number;
  dt: number;
  days: number;
  synodic: number;
  limit: number;
  official: { spacecraft: number; mse: number };
  target_runs: Run[];
  craft: Craft[];
}

export type WinId = 'signal' | 'telemetry' | 'craft' | 'ring' | 'morse';

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}
