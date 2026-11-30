import type { CSSProperties, MouseEvent as ReactMouseEvent, ReactNode } from 'react';
import type { Rect, WinId } from '../types';

interface Props {
  id: WinId;
  title: string;
  rect: Rect;
  z: number;
  active: boolean;
  mobileHeight: number;
  onFocus: (id: WinId) => void;
  onMove: (id: WinId, x: number, y: number) => void;
  children: ReactNode;
}

export function Window({ id, title, rect, z, active, mobileHeight, onFocus, onMove, children }: Props) {
  const startDrag = (e: ReactMouseEvent<HTMLDivElement>) => {
    if (window.innerWidth <= 1200) return;
    const sx = e.clientX;
    const sy = e.clientY;
    const ox = rect.x;
    const oy = rect.y;
    const move = (ev: MouseEvent) => onMove(id, ox + ev.clientX - sx, oy + ev.clientY - sy);
    const up = () => {
      window.removeEventListener('mousemove', move);
      window.removeEventListener('mouseup', up);
    };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', up);
  };

  const style = {
    left: rect.x,
    top: rect.y,
    width: rect.w,
    height: rect.h,
    zIndex: z,
    '--mh': `${mobileHeight}px`,
  } as CSSProperties;

  return (
    <div className={'fui-window' + (active ? ' active' : '')} style={style} onMouseDown={() => onFocus(id)}>
      <div className="fui-titlebar" onMouseDown={startDrag}>
        <span>{title}</span>
        <div className="fui-win-controls">
          <span>_</span>
          <span>□</span>
          <span>×</span>
        </div>
      </div>
      <div className="fui-body">{children}</div>
    </div>
  );
}
