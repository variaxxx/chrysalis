"use client";

import { useEffect, useRef } from "react";

const lineWidth = 44;
const turningPoints = [
  [0, 0.82],
  [0.22, 0.23],
  [0.42, 0.72],
  [0.66, 0.14],
  [0.84, 0.47],
  [1, 0.18],
] as const;

/** Draws a full-width wave with uniform thickness at every bend. */
export function LoginWave() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return;

    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      if (!width || !height) return;

      const pixelRatio = window.devicePixelRatio || 1;
      canvas.width = Math.round(width * pixelRatio);
      canvas.height = Math.round(height * pixelRatio);
      context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);

      const gradient = context.createLinearGradient(0, height, width, 0);
      gradient.addColorStop(0, "#76adff");
      gradient.addColorStop(0.56, getComputedStyle(canvas).color);
      gradient.addColorStop(1, "#3886ff");

      context.strokeStyle = gradient;
      context.lineWidth = lineWidth;
      context.lineJoin = "round";
      context.beginPath();

      const artHeight = Math.min(height - lineWidth, width * 0.64);
      const top = (height - artHeight) / 2;
      const points = turningPoints.map(([x, y]) => ({
        x: x * (width + 2 * lineWidth) - lineWidth,
        y: top + y * artHeight,
      }));
      let [previous, ...remaining] = points;
      context.moveTo(previous.x, previous.y);

      for (const point of remaining) {
        const handle = (point.x - previous.x) * 0.55;
        context.bezierCurveTo(
          previous.x + handle, previous.y,
          point.x - handle, point.y,
          point.x, point.y,
        );
        previous = point;
      }
      context.stroke();
    });

    observer.observe(canvas);
    return () => observer.disconnect();
  }, []);

  return <canvas ref={ref} aria-hidden="true" className="absolute inset-0 block size-full text-accent" />;
}
