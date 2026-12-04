# SafeHome demo rooms

`room_cluttered.jpg` and `room_safe.jpg` are AI-generated photorealistic demo assets (1536×1024, 3:2) showing the same room before and after fixes. They are not photos of real homes, measured reconstructions, or safety certifications.

Normalized bounding boxes (0-1000: x1, y1, x2, y2) pinned in `../scan_samples.py` and `../../repo/seed.py`:

| Sample | Type | Zone | Box |
|---|---|---|---|
| room_cluttered | LOOSE_RUG | FLOOR_CENTER | 170, 640, 650, 965 |
| room_cluttered | CLUTTER | FLOOR_LEFT | 40, 615, 295, 905 |
| room_cluttered | CABLE | FLOOR_BACK | 490, 670, 945, 845 |
| room_cluttered | POOR_LIGHTING | WALL_RIGHT | 750, 0, 955, 410 |
| room_cluttered | UNSTABLE_FURNITURE | WALL_LEFT | 88, 90, 268, 645 |
| room_safe | POOR_LIGHTING | WALL_BACK | 830, 60, 955, 370 |

If an image or box changes, update the sample definitions, the deterministic seed and the tests together.
