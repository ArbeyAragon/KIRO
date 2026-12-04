import fc from "fast-check";
import { describe, expect, it } from "vitest";

import { bboxToOverlay, formatObservationsIndex, zoneCoordinates } from "./observations";

describe("Observation display properties", () => {
  it("keeps arbitrary bounding boxes inside the normalized overlay", () => {
    fc.assert(
      fc.property(
        fc.record({
          x1: fc.integer(),
          y1: fc.integer(),
          x2: fc.integer(),
          y2: fc.integer(),
        }),
        (box) => {
          const overlay = bboxToOverlay(box);
          expect(overlay.x).toBeGreaterThanOrEqual(0);
          expect(overlay.y).toBeGreaterThanOrEqual(0);
          expect(overlay.x + overlay.width).toBeLessThanOrEqual(1000);
          expect(overlay.y + overlay.height).toBeLessThanOrEqual(1000);
        },
      ),
    );
  });

  it("formats every integer as an index from 0 to 100", () => {
    fc.assert(
      fc.property(fc.integer(), (value) => {
        const result = Number(formatObservationsIndex(value));
        expect(result).toBeGreaterThanOrEqual(0);
        expect(result).toBeLessThanOrEqual(100);
      }),
    );
  });

  it("maps every backend room zone", () => {
    expect(Object.keys(zoneCoordinates).sort()).toEqual([
      "doorway",
      "floor_back",
      "floor_center",
      "floor_left",
      "floor_right",
      "stairs",
      "wall_back",
      "wall_left",
      "wall_right",
    ]);
  });
});
