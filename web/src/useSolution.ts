import { useEffect, useState } from 'react';
import type { Solution } from './types';

export type SolutionState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; solution: Solution };

export function useSolution(): SolutionState {
  const [state, setState] = useState<SolutionState>({ status: 'loading' });

  useEffect(() => {
    let cancelled = false;
    fetch(`${import.meta.env.BASE_URL}solution.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<Solution>;
      })
      .then((solution) => {
        if (!cancelled) setState({ status: 'ready', solution });
      })
      .catch((e: unknown) => {
        if (!cancelled) {
          setState({ status: 'error', message: e instanceof Error ? e.message : String(e) });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return state;
}
