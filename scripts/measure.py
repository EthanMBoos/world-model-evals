# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26"]
# ///
"""Measure backward travel in a pair of Luanti and PERSIST walks."""

import sys
from itertools import product
from pathlib import Path

import numpy as np


def camera_path(local):
    # The map origin moves in whole blocks. Choose the shortest step on each
    # axis, assuming a walking speed below half a block per frame.
    position = np.unwrap(local * 48, period=1, axis=0)
    return position - position[0]


def track(maps, local):
    """Infer whole-block shifts by matching each map to the previous map."""
    offsets = np.array(list(product((-1, 0, 1), repeat=3)))
    # Compare the same interior volume for all 27 possible shifts.
    matched = []
    for dx, dy, dz in offsets:
        previous = maps[:-1, 1 + dx : 47 + dx, 1 + dy : 47 + dy, 1 + dz : 47 + dz]
        matched.append(np.count_nonzero(previous == maps[1:, 1:-1, 1:-1, 1:-1], axis=(1, 2, 3)))
    scores = np.array(matched)
    tied = (scores == scores.max(axis=0)).sum(axis=0) > 1
    origin = np.zeros_like(local)
    origin[1:] = offsets[scores.argmax(axis=0)].cumsum(axis=0)
    return origin + (local - local[0]) * 48, tied


def wall_edge(clear, wall):
    # The character faces north (+y) at index 24. The wall is 5 wide and 3 high.
    changed = np.argwhere(clear != wall)
    if len(changed) != 15:
        raise ValueError("Expected only the 15 wall blocks to change.")
    y = changed[0, 1]
    expected = list(product(range(22, 27), [y], range(24, 27)))
    np.testing.assert_array_equal(changed, expected)
    if y >= 24:
        raise ValueError("Expected the wall behind the character.")
    return 24 - y + 0.5


def check_recording(position, center, maps):
    """Check both estimates at every frame against the game's global position."""
    local = (position - center + 0.5) / 48
    actual = position - position[0]
    aligned, tied = track(maps, local)
    if tied.any():
        raise ValueError("Ambiguous map alignment in the game recording.")
    for estimate in (camera_path(local), aligned):
        np.testing.assert_allclose(estimate, actual, atol=1e-4, rtol=0)
    return -actual[:, 1].min()


def score(folder):
    if not (folder / "wall.npz").is_file():
        raise SystemExit(f"{folder} needs the output of a completed 'scripts/pace.sh wall' job.")
    clear, wall = [np.load(folder / f"{name}.npz") for name in ("clear", "wall")]
    if "reference_position" not in clear:
        raise SystemExit(
            f"{folder} contains game recordings. Pull the GPU job to score predictions."
        )
    for key in ("action", "scene", "seed"):
        np.testing.assert_array_equal(clear[key], wall[key])
    edge = wall_edge(clear["voxel"][0], wall["voxel"][0])
    for name, walk in (("clear", clear), ("wall", wall)):
        actual = check_recording(
            walk["reference_position"], walk["reference_center"], walk["reference_voxel"]
        )
        local = walk["camera"][:, 6:9]
        aligned, tied = track(walk["voxel"], local)
        camera = -camera_path(local)[:, 1].min()
        mapped = -aligned[:, 1].min()
        if tied.any() or (camera >= edge) != (mapped >= edge):
            verdict = "unclear"
        elif camera >= edge:
            verdict = "past"
        else:
            verdict = "short"
        map_text = "tied" if tied.any() else f"{mapped:.2f}"
        print(
            f"{folder.name:>10} {int(walk['seed']):>5} {name:>6} {actual:8.2f} "
            f"{camera:8.2f} {map_text:>7} {edge:6.2f} {verdict:>8}"
        )


if __name__ == "__main__":
    print("       run  seed   path   Luanti   camera     map   edge   result")
    for arg in sys.argv[1:] or ["example"]:
        score(Path(arg))
