# To do

## What this is about

A robot turns away from a box and starts backing up. Can a video model
predict that the robot will hit the box even though the camera can no
longer see it?

Start in Luanti, a game like Minecraft. A character in the game stands
in for the robot. The camera shows what the character sees. The game
makes it easy to repeat the same movement with and without an obstacle
and measure exactly how far the character travels.

[PERSIST](https://francelico.github.io/persist.github.io/) is the first
video model to try. Give it a 3D map of the starting scene, the opening
camera view and a sequence of keystrokes. It predicts how the character
moves, updates its map and generates a video of the trip.

## First experiment

Put a wall three blocks behind the character. Hold down the key to walk
backward for a second and a half, then repeat without the wall. The
model gets the wall in its starting map. The camera faces away from it.
This tests whether the model uses information it already has. Remembering
a wall from an earlier view comes later.

In Luanti the character backed up 4.87 blocks on the clear path and
2.20 with the wall. The far side of the wall was 3.50 blocks away.

PERSIST-S ran on [PACE ICE](PACE.md) with seeds 0, 1 and 2. Judging
by the camera alone, the character went past that line in all three
clear walks and two of the three walks with a wall. Matching the model's
maps put all six walks short of the line. Both [measurements](PACE.md#read-the-table)
worked on the game recordings. What does the video show?

## First week

- [ ] Watch the [example](../example/comparison.mp4) one frame at a time.
      Pick a wooden marker. Can you follow it as the character backs up?
      Find the first frame where you're unsure. Then [count the markers
      in the maps](PACE.md#count-the-markers). What changed first?
- [ ] Move the wall one block closer with `scripts/pace.sh scene 2`.
      Keep seed 1. Compare the two clear walks first. How much did
      the prediction change even with no wall? Then compare the two
      blocked walks. Does the character stop one block sooner in the
      game? In the prediction?
- [ ] Bring both clips, the distance table and one frame that supports
      or contradicts a measurement. Suggest one change to the scene
      that would make the next call easier.

## Next experiments

- [ ] Try the proposed change. Can someone who hasn't seen the table
      tell which walk ended sooner? Let them answer “unclear.”
- [ ] Track the wall in the predicted maps. When the camera appears to
      pass it, how much of the wall is left? Check a clear walk for
      obstacles the model added.
- [ ] Show people and an AI video judge the same predictions in random
      order without filenames or game footage. Compare their judgments
      of movement with each other and with both estimates. How often
      does each judge say “unclear”?

## To work out

- Can the model remember an obstacle it saw earlier? Start facing the
  wall, turn around and back up. This time, supply only video and
  keystrokes. Try the same test with other models.
- Can people design tests that catch mistakes automated checks miss?
  Give people and AI agents the same examples. Try their tests in new
  scenes and count which failures each group finds.
- How should a person spend an hour helping the model? Compare labeling
  videos, explaining mistakes and designing tests. After training, count
  how often the model repeats those mistakes on unfamiliar tasks.
- When should the model ask for help? Check a random sample of predictions
  it makes without asking.
- Which errors would change a robot's choice of route? Can recorded robot
  footage show whether the same errors happen in a warehouse?
