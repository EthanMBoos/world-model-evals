"""Predict two walks that differ only in the initial 3D map."""

import sys
from pathlib import Path

import numpy as np
import torch
from accelerate import Accelerator
from accelerate.utils import set_seed
from measure import check_recording, wall_edge
from scripts.run_inference import Args, VoxelFirstPipeline, resolve_checkpoints
from torchvision.io import write_video
from utils.camera_util import compute_extrinsics, matrix_to_rotation_6d


def check_pair(clear, wall):
    for key in ("action", "direction", "position", "center", "fov"):
        a, b = clear[key], wall[key]
        np.testing.assert_array_equal(
            a if key == "action" else a[0], b if key == "action" else b[0]
        )
    edge = wall_edge(clear["voxel"][0], wall["voxel"][0])
    distances = [
        check_recording(walk["position"], walk["center"], walk["voxel"]) for walk in (clear, wall)
    ]
    if distances[0] <= edge or distances[1] >= edge - 1:
        raise ValueError("Expected a clear walk past the wall and a blocked walk before it.")
    print("Far edge", edge, "recorded distances", distances)


def main(scene_dir, output, seed):
    clear, wall = [dict(np.load(scene_dir / f"{name}.npz")) for name in ("clear", "wall")]
    check_pair(clear, wall)
    # The two game renders can differ slightly. Share every input except the map.
    pos = torch.tensor((clear["position"][:1] - clear["center"][:1] + 0.5) / 48)
    rotation = compute_extrinsics(pos, torch.tensor(clear["direction"][:1]))[:, :3, :3]
    camera = torch.cat(
        [matrix_to_rotation_6d(rotation), pos, torch.tensor(clear["fov"][:1, None])], dim=1
    )
    context = {
        "action": torch.tensor(clear["action"]).float()[None],
        "camera": camera.float()[None],
        "pixel": torch.tensor(clear["rgb"][:1]).permute(0, 3, 1, 2).float()[None] / 127.5 - 1,
    }

    accelerator = Accelerator(mixed_precision="bf16")
    print("GPU", torch.cuda.get_device_name(), "scene", scene_dir.name, "seed", seed)
    args = Args(checkpoints_namespace="PERSIST-team")
    pipe = VoxelFirstPipeline.from_pretrained(
        args.pipeline_path,
        device=accelerator.device,
        accelerator=accelerator,
        custom_checkpoint_cfg=resolve_checkpoints(args),
    )
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, scene in (("clear", clear), ("wall", wall)):
        print(name)
        set_seed(seed)
        context["voxel"] = torch.tensor(scene["voxel"][:1]).long()[None]
        with accelerator.autocast():
            result = pipe(
                context,
                len(scene["action"]),
                output_latents=False,
                pixel_use_x0=True,
                use_camera_gt=False,
                use_kv_cache=True,
            )
        np.savez_compressed(
            output / f"{name}.npz",
            seed=seed,
            scene=scene_dir.name,
            camera=result["camera"][0].float().numpy(),
            voxel=result["voxel"][0].numpy(),
            action=scene["action"],
            reference_position=scene["position"],
            reference_voxel=scene["voxel"],
            reference_center=scene["center"],
        )
        frames = ((result["pixel"][0].permute(0, 2, 3, 1) + 1) * 127.5).clamp(0, 255).byte()
        write_video(str(output / f"{name}.mp4"), frames, fps=args.fps)
        rows.append(torch.cat((torch.tensor(scene["rgb"]), frames), dim=2))
    write_video(str(output / "comparison.mp4"), torch.cat(rows, dim=1), fps=args.fps)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
