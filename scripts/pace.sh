#!/usr/bin/env bash
# Run from the project on an ICE login node. See docs/PACE.md.
set -euo pipefail

root="$HOME/scratch/world-model-evals"
repo="$(cd "$(dirname "$0")/.." && pwd)"
usage() {
    cat <<'HELP'
On an ICE login node, run these in order. Wait for each job to finish.
  scripts/pace.sh setup                   Install PERSIST and download weights
  scripts/pace.sh build-game              Build Luanti on a CPU node
  scripts/pace.sh scene [2|3|4]           Record both walks, wall distance in blocks (default 3)
  scripts/pace.sh wall SCENE_JOB [SEED]   Predict both walks on one GPU (default seed 0)
  scripts/pace.sh sample                  Run the authors' GPU example after setup

On a laptop, set PACE_HOST to your ICE SSH destination.
  scripts/pace.sh pull JOB                Copy outputs to runs/JOB
HELP
}

case "${1:-}" in
    ""|-h|--help) usage; exit ;;
    pull)
        : "${PACE_HOST:?Set PACE_HOST to your ICE SSH destination}"
        [[ ${2:-} =~ ^[0-9]+$ ]] || { usage >&2; exit 1; }
        mkdir -p "$repo/runs/$2"
        rsync -a "$PACE_HOST:scratch/world-model-evals/runs/$2/" "$repo/runs/$2/"
        echo "runs/$2"
        exit ;;
    setup|sample|build-game|scene|wall)
        if [[ $1 == wall ]]; then
            [[ ${2:-} =~ ^[0-9]+$ && ${3:-0} =~ ^[0-9]+$ ]] || { usage >&2; exit 1; }
            if [[ ! -s "$root/runs/$2/wall.npz" || -f "$root/runs/$2/clear.mp4" ]]; then
                echo "Use the job number from a completed 'scripts/pace.sh scene' run." >&2
                exit 1
            fi
        elif [[ $1 == scene && ! ${2:-3} =~ ^[234]$ ]]; then
            usage >&2; exit 1
        fi
        mkdir -p "$root"/{logs,runs}
        resources=(--partition=ice-cpu --cpus-per-task=6 --mem=32G --time=00:45:00)
        case "$1" in
            build-game) resources=(--partition=ice-cpu --cpus-per-task=24 --mem=64G --time=00:30:00) ;;
            sample|wall) resources=(--partition=coe-gpu --constraint=HX00 --gres=gpu:1
                                    --cpus-per-task=6 --mem=64G --time=00:30:00) ;;
        esac
        job=$(sbatch --parsable --job-name="persist-$1" "${resources[@]}" \
            --chdir="$repo" --output="$root/logs/%j.log" "$repo/scripts/pace.sh" "run-$1" "$repo" "${@:2}")
        job=${job%%;*}
        echo "Submitted job $job. Log: $root/logs/$job.log"
        exit ;;
    run-setup|run-sample|run-build-game|run-scene|run-wall)
        : "${SLURM_JOB_ID:?Submit through Slurm}"
        repo="$2" ;;
    *) usage >&2; exit 1 ;;
esac

module load cuda/12.6.1
export UV_CACHE_DIR="$root/uv/cache" UV_PYTHON_INSTALL_DIR="$root/uv/python"
export HF_HOME="$root/hf" XDG_CACHE_HOME="$root/cache"
export TORCH_EXTENSIONS_DIR="$root/extensions" MAX_JOBS=6
export UV_HTTP_TIMEOUT=300 HF_HUB_DOWNLOAD_TIMEOUT=300
export PATH="$HOME/.local/bin:$PATH"
cd "$root"
revision=b37a211667b9c2fb27174790f517cc7019cf103b
if [[ $1 == run-build-game ]]; then
    exec "$repo/scripts/build-game.sh"
elif [[ $1 == run-scene ]]; then
    export PYTHONPATH="$root/PERSIST:$root/PERSIST/gym_envs/craftium"
    export LIBGL_ALWAYS_SOFTWARE=1
    cd PERSIST/gym_envs/craftium
    mkdir -p locale
    xvfb-run -a ../../.venv/bin/python -u "$repo/scripts/scene.py" "$root/runs/$SLURM_JOB_ID" "${3:-3}"
elif [[ $1 == run-setup ]]; then
    if [[ ! -d PERSIST/.git ]]; then
        git init -q PERSIST
        git -C PERSIST remote add origin https://github.com/francelico/PERSIST.git
    fi
    if ! git -C PERSIST cat-file -e "$revision^{commit}" 2>/dev/null; then
        git -C PERSIST fetch --depth=1 origin "$revision"
    fi
    git -C PERSIST checkout --detach "$revision"
    git -C PERSIST submodule update --init --depth 1 gym_envs/craftium
    cd PERSIST
    uv sync --group cu --python 3.11 --inexact
    uv pip install av==14.2.0 wheel
    uv pip install --no-build-isolation 'git+https://github.com/NVlabs/nvdiffrast.git@v0.3.3'
    for model in voxel-encoder voxel-decoder pixel-vae camera-model voxel-denoiser-s pixel-denoiser voxel-class-embedder; do
        .venv/bin/hf download "PERSIST-team/persist-$model" model.safetensors
    done
    .venv/bin/hf download --repo-type dataset PERSIST-team/persist-eval-sample \
        --revision d3a3bee6560304397093ae66523451b9e0d067f7 --local-dir "$root/sample" \
        dataset_params.json mt_voxel_classdict.json metadata.csv \
        level_001/data.npz level_001/rgb.mp4 voxel_classes/level_001.npz
    test -s "$root/sample/dataset_params.json"
    echo "PERSIST setup complete"
else
    cd PERSIST
    [[ $(git rev-parse HEAD) == "$revision" ]] || exit 1
    # PyTorch needs the environment's ninja executable to build nvdiffrast.
    export PATH="$PWD/.venv/bin:$PATH" PYTHONPATH="$PWD" HF_HUB_OFFLINE=1
    if [[ $1 == run-wall ]]; then
        python -u "$repo/scripts/wall.py" "$root/runs/$3" "$root/runs/$SLURM_JOB_ID" "${4:-0}"
    else
        python -u "$repo/scripts/sample.py" "$root/runs/$SLURM_JOB_ID"
    fi
fi
