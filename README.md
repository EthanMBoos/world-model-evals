# world-model-evals

**When can a robot trust a video of what might happen next?**

A warehouse robot has two ways to reach a shelf. The short route goes
down an aisle blocked by a box. The long route goes around it.

Before moving, the robot tries both routes in a video world model. It
gives the model what its camera sees and the moves it plans to make.
The model generates a video of each trip.

In the video of the short route, the robot looks away for a moment.
When it looks back, the box is gone. The robot picks the short route.
In the warehouse, the box is still there.

Ask a thousand agents whether the robot reached the shelf in the video
and they could all correctly say yes. A person reviewing the trip might
ask a different question. **Who moved the box?**

Turn that question into a test. Leave a box alone, look away and check
that it still blocks the aisle. A computer can repeat the test in
thousands of rooms. The goal is to learn which mistakes change a robot's
decisions and how far a few human corrections can go.

## Gut check

Watch [two walks](example/comparison.mp4). A character walks backward
in Luanti, a game like Minecraft. The top row shows a clear path. In
the bottom row there's a wall behind the character. The game is on
the left and [PERSIST](https://francelico.github.io/persist.github.io/)
predicts the video on the right. Can you tell when the character stops?

From the repo root on a laptop with [uv](https://docs.astral.sh/uv/), run

```bash
uv run scripts/measure.py
```

This checks two ways to measure travel against the game's own positions,
then tries both on the predictions. On the clear path the camera gives
4.92 blocks and the map gives 0.43. [What went wrong?](docs/TODO.md#first-experiment)

## Try another wall

Run `scripts/pace.sh` to list the commands. After [setup on PACE ICE](docs/PACE.md),
record two walks on a CPU. Wait for that job to finish and replace
`SCENE_JOB` with its number to predict both walks on one GPU.

```bash
scripts/pace.sh scene 2             # Move the wall one block closer.
scripts/pace.sh wall SCENE_JOB 1    # Use the same random seed for both walks.
```

On your laptop, [set PACE_HOST](docs/PACE.md#copy-the-results) and use
the GPU job number for `JOB`.

```bash
scripts/pace.sh pull JOB
uv run scripts/measure.py runs/JOB
```

See [the first week](docs/TODO.md#first-week) for what to try next.
