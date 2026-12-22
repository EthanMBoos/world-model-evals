# Run the wall experiment on Georgia Tech PACE ICE

## Setup

Start in a clone of this repo on an ICE login node with `uv` on the path.
Use the same version of the repo on your laptop. Each command below
submits a Slurm job. Wait for each one to reach `COMPLETED` before
starting the next.

```bash
scripts/pace.sh setup
scripts/pace.sh build-game
```

Both use CPUs. The first installs [PERSIST-S](https://github.com/francelico/PERSIST#inference)
and downloads the weights and [a recorded episode](https://huggingface.co/datasets/PERSIST-team/persist-eval-sample).
The second builds Luanti and its Python interface. They share
`~/scratch/world-model-evals`. Run them once while those files are in place.

Use the job number printed at submission for `JOB`.

```bash
squeue --me
sacct -Xj JOB -o JobID,State,Elapsed
tail -f ~/scratch/world-model-evals/logs/JOB.log
```

## Record two walks

```bash
scripts/pace.sh scene 3
```

This CPU job builds a flat path with wooden markers every two blocks.
It records 36 frames at 24 frames per second of walking backward, once
with a clear path and once with a wall. The number sets the distance to
the center of the wall in blocks. Choose 2, 3 or 4.

## Predict both walks

Replace `SCENE_JOB` with the completed recording job's number. Reuse it
to try other random seeds on exactly the same recordings.

```bash
scripts/pace.sh wall SCENE_JOB 1
```

This requests one H100 or H200 on `coe-gpu`. A pair took about three
minutes on an H100 here, excluding queue time. The first run also builds
the renderer.

The script checks that the starting maps differ only in the 15 blocks
of the wall and that only the clear walk passes its location. Both
predictions get the clear walk's opening image and camera pose, the same
keystrokes and the same random seed. Only the starting map changes.
PERSIST predicts the rest of the camera positions, maps and images.
Separate recording jobs can render slightly different opening images.

## Copy the results

On your laptop, set your ICE login and replace `JOB` with the GPU job
number. The copy uses `rsync` over SSH.

```bash
export PACE_HOST=YOUR_USERNAME@login-ice.pace.gatech.edu
scripts/pace.sh pull JOB
uv run scripts/measure.py runs/JOB
```

If you already have a shared SSH connection at `~/.ssh/ice-ctl`, run
`export RSYNC_RSH="ssh -S $HOME/.ssh/ice-ctl"` before the copy.

Open `runs/JOB/comparison.mp4` to compare the game on the left with
PERSIST on the right. The clear path is on top. Use `clear.mp4` and
`wall.mp4` to watch just the predictions.

Each matching `.npz` file contains the seed, scene job number, controls
(`action`), predicted camera poses (`camera`) and maps (`voxel`). The
game supplies `reference_position`, `reference_center` and `reference_voxel`.
Run `uv run scripts/measure.py example runs/JOB` to compare your results
with the example in one table.

## Read the table

Each distance is the farthest the camera moved backward in blocks.
`Luanti` comes from the game's global positions. PERSIST gives positions
relative to a moving 48-block map. The script estimates travel two ways.

- `camera` assumes movement of less than half a block per axis per frame.
  When the map shifts by a whole block, it picks the shortest step.
- `map` matches blocks in successive maps to estimate how far the map
  shifted, then adds the camera's movement within it. This can fail if
  the model redraws the ground.

Both methods must match the game within 0.0001 blocks on every axis at
every recorded frame. Generated walks have no such check. `edge` is the
distance to the far side of the wall, including on the clear path where
the wall would have been. `past` means both estimates reached that line.
`short` means both stayed short of it. `unclear` means they disagree on
crossing or two map shifts tied. A short walk alone cannot establish
that the character hit the wall.

## Count the markers

The path has two rows of wooden blocks. In these maps, 720 means wood.
From the repo root, count the wooden blocks in each frame.

```bash
uv run --with numpy python - <<'PY'
import numpy as np

walk = np.load("example/clear.npz")
for key in ("reference_voxel", "voxel"):
    print(key, (walk[key] == 720).sum(axis=(1, 2, 3)))
PY
```

In the fifth frame, the game's map still has 36 wooden blocks. The
predicted map has one. This is also the first frame where the two
estimates of backward movement differ by a block.

## Original PERSIST sample

After `setup`, `scripts/pace.sh sample` replays the first 96 frames of
level 001 on one GPU. It skips the game build. Pull the job as above.
It saves `comparison.mp4`, `generated.mp4` and `state.npz`. The measurement
script expects a pair of wall experiment files.
