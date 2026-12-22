"""Run the PERSIST-S example with its initial 3D map on one ICE GPU."""

import sys
from pathlib import Path

import numpy as np
import torch
from accelerate import Accelerator
from accelerate.utils import set_seed
from torchvision.io import write_video

from scripts.run_inference import (
    Args,
    VoxelFirstPipeline,
    build_context,
    build_dataloader,
    resolve_checkpoints,
)


def main(output):
    args = Args(
        checkpoints_namespace="PERSIST-team",
        dataset_path="../sample",
        eval_instances="level_001",
        num_frames=96,
    )
    accelerator = Accelerator(mixed_precision="bf16")
    print("GPU", torch.cuda.get_device_name(), "episode", args.eval_instances)
    set_seed(0)
    batch = next(iter(build_dataloader(args)))
    context = build_context(batch, args.num_frames, use_camera_gt=False, include_initial_voxel_frame=True)
    pipe = VoxelFirstPipeline.from_pretrained(
        args.pipeline_path,
        device=accelerator.device,
        accelerator=accelerator,
        custom_checkpoint_cfg=resolve_checkpoints(args),
    )
    with accelerator.autocast():
        result = pipe(
            context, args.num_frames, output_latents=False, pixel_use_x0=True,
            use_camera_gt=False, use_kv_cache=True,
        )

    output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        output / "state.npz",
        camera=result["camera"][0].float().numpy(),
        voxel=result["voxel"][0].numpy(),
        action=context["action"][0].numpy(),
        reference_camera=batch["camera"][0].numpy(),
        reference_voxel=batch["voxel_classes"][0].short().numpy(),
    )

    # Left to right: Luanti recording and PERSIST prediction.
    frames = torch.cat([batch["raw_images"][0], result["pixel"][0]], dim=3)
    frames = ((frames.permute(0, 2, 3, 1) + 1) * 127.5).clamp(0, 255).byte()
    write_video(str(output / "comparison.mp4"), frames, fps=args.fps)
    write_video(str(output / "generated.mp4"), frames[:, :, frames.shape[2] // 2:], fps=args.fps)
    print(f"Saved {len(frames)} frames and 3D states to {output}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
