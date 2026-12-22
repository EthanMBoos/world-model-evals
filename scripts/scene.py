"""Record the same backward walk twice in Luanti, with and without a wall."""

import json
import os
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
from craftium.wrappers import NueToEnuVoxelObs
from utils.action_util import MultiDiscreteActionWrapper


def record(distance, output, lookup):
    base = gym.make(
        "Craftium/OpenWorldCreative-v0",
        env_dir=str(Path.cwd() / "craftium-envs/openworld-creative"),
        minetest_dir=str(Path.cwd()),
        run_dir_prefix=os.environ.get("TMPDIR", "/tmp"),
        obs_width=640,
        obs_height=360,
        voxel_obs_rx=24,
        voxel_obs_ry=24,
        voxel_obs_rz=24,
        enable_voxel_obs=True,
        offscreen_sdl=False,
        init_frames=0,
        fps_max=24,
        pmul=1,
        minetest_conf={
            "fov": 72,
            "world_start_time": 12000,
            "time_speed": 0,
            "starting_inventory_creative": "mcl_core:wood,mcl_core:stone",
            "wall_distance": distance,
            "viewing_range": 30,
            "max_block_send_distance": 3,
            "performance_tradeoffs": False,
            "enable_clouds": False,
            "enable_fog": True,
            "font_size": 5,
            "mono_font_size": 5,
            "font_shadow": False,
        },
    ).unwrapped
    env = NueToEnuVoxelObs(MultiDiscreteActionWrapper(base))
    folder = Path(base.mt.run_dir)
    # Only change this process's private copy of the game.
    with (folder / "mods/craftium_env/init.lua").open("a") as f:
        f.write("\n" + Path(__file__).with_name("path.lua").read_text())
    try:
        obs, info = env.reset(seed=7)
        idle = np.zeros(4, dtype=int)
        for _ in range(240):
            obs, _, _, _, info = env.step(idle)
        print("Start", info["player_pos"], info["cam_dir"], info["voxel_obs_center"])
        frames, maps, centers, positions, directions, fovs = [], [], [], [], [], []
        back = np.array([2, 0, 0, 0])
        for _ in range(36):
            nodes = info["voxel_obs"][:48, :48, :48]
            classes = lookup[nodes[..., 0], nodes[..., 1]]
            if classes.min() < 0:
                raise ValueError(np.unique(nodes[classes < 0], axis=0)[:10])
            maps.append(classes)
            frames.append(obs.copy())
            centers.append(info["voxel_obs_center"])
            positions.append(info["cam_pos"])
            directions.append(info["cam_dir"])
            fovs.append(info["cam_fov_x"])
            obs, _, _, _, info = env.step(back)
        print("Finish", positions[-1], "movement", positions[-1] - positions[0])
        np.savez_compressed(
            output,
            rgb=frames,
            voxel=maps,
            center=centers,
            position=positions,
            direction=directions,
            fov=fovs,
            action=np.tile(env.env.multihot(back), (len(frames), 1)),
        )
    except Exception:
        print((folder / "stderr.txt").read_text()[-2400:])
        raise
    finally:
        base.close()


def main(output, distance):
    output.mkdir(parents=True, exist_ok=True)
    classes = json.loads(Path("../../../sample/mt_voxel_classdict.json").read_text())[
        "node_classes"
    ]
    lookup = np.full((65536, 256), -1, dtype=np.int16)
    for label, pair in classes.items():
        lookup[tuple(pair)] = int(label)
    for name in ("clear", "wall"):
        record(distance if name == "wall" else 0, output / f"{name}.npz", lookup)


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
