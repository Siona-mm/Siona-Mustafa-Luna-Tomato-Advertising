import { C } from './theme';

export function drawBrackets(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  len = 10,
  color: string = C.border,
): void {
  ctx.strokeStyle = color;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x, y + len);
  ctx.lineTo(x, y);
  ctx.lineTo(x + len, y);
  ctx.moveTo(x + w - len, y);
  ctx.lineTo(x + w, y);
  ctx.lineTo(x + w, y + len);
  ctx.moveTo(x, y + h - len);
  ctx.lineTo(x, y + h);
  ctx.lineTo(x + len, y + h);
  ctx.moveTo(x + w - len, y + h);
  ctx.lineTo(x + w, y + h);
  ctx.lineTo(x + w, y + h - len);
  ctx.stroke();
}

export function paintStates(
  ctx: CanvasRenderingContext2D,
  x0: number,
  pw: number,
  n: number,
  y: number,
  h: number,
  colorAt: (i: number) => string | null,
): void {
  const sx = (i: number) => x0 + (i / n) * pw;
  let i = 0;
  while (i < n) {
    const c = colorAt(i);
    if (c === null) {
      i++;
      continue;
    }
    let j = i + 1;
    while (j < n && colorAt(j) === c) j++;
    ctx.fillStyle = c;
    ctx.fillRect(sx(i), y, Math.max(1, sx(j) - sx(i)), h);
    i = j;
  }
}
