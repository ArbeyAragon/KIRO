import type { BoundingBoxResponse } from "./api";

export interface OverlayBox {
  x: number;
  y: number;
  width: number;
  height: number;
  centerX: number;
  centerY: number;
}

export function bboxToOverlay(box: BoundingBoxResponse): OverlayBox {
  const x1 = Math.min(1000, Math.max(0, box.x1));
  const y1 = Math.min(1000, Math.max(0, box.y1));
  const x2 = Math.min(1000, Math.max(x1, box.x2));
  const y2 = Math.min(1000, Math.max(y1, box.y2));
  return {
    x: x1,
    y: y1,
    width: x2 - x1,
    height: y2 - y1,
    centerX: x1 + (x2 - x1) / 2,
    centerY: y1 + (y2 - y1) / 2,
  };
}

export function formatObservationsIndex(value: number): string {
  return String(Math.min(100, Math.max(0, Math.round(value))));
}

export const zoneCoordinates: Record<string, [number, number, number]> = {
  floor_center: [0, 0.2, 0],
  floor_left: [-2.2, 0.2, 0.8],
  floor_right: [2.2, 0.2, 0.8],
  floor_back: [0, 0.2, -2.2],
  wall_left: [-2.8, 1.7, 0],
  wall_right: [2.8, 1.7, 0],
  wall_back: [0, 1.7, -2.8],
  doorway: [0, 1.2, 2.8],
  stairs: [2.2, 0.6, 2.2],
};
