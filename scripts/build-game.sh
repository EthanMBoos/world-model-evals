#!/usr/bin/env bash
# Build the Luanti client and Python bridge in the pinned Craftium source tree.
set -euo pipefail
cd "$HOME/scratch/world-model-evals/PERSIST"
export PATH="$PWD/.venv/bin:$PATH"
uv pip install gymnasium==0.29.1 pygame==2.6.1
cd gym_envs/craftium
git submodule update --init --depth 1 craftium-envs/common_games/VoxeLibre
cmake -S . -B build -DRUN_IN_PLACE=ON -DCMAKE_BUILD_TYPE=Release \
    -DUSE_SDL2=OFF -DENABLE_LTO=OFF -DENABLE_SOUND=OFF -DENABLE_GETTEXT=OFF \
    -DBUILD_UNITTESTS=OFF -DBUILD_DOCUMENTATION=OFF -DENABLE_CURL=OFF
cmake --build build --parallel "$SLURM_CPUS_PER_TASK"
gcc -shared -O2 -fPIC -I"$(python -c 'import sysconfig; print(sysconfig.get_path("include"))')" \
    -I"$(python -c 'import numpy; print(numpy.get_include())')" mt_server.c -o mt_server.so
python -c 'import craftium, mt_server'
test -x bin/minetest
echo "Game build complete"
