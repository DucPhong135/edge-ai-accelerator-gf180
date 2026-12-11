#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo_root"

python_bin="$repo_root/.toolchain/flow/bin/python"
if [[ ! -x "$python_bin" ]]; then
    python_bin=python3
fi
export PATH="$repo_root/.toolchain/flow/bin:$PATH"

# Match the GF180 LibreLane version used by tt-gds-action@ttgf26c.
image=ghcr.io/librelane/librelane:3.0.14
# Keep PDK extraction on Docker's Linux filesystem, especially under WSL.
pdk_volume=edge-ai-gf180-pdk
mkdir -p runs
run_dir=$(mktemp -d "$repo_root/runs/option-a-gf180.XXXXXX")
printf 'Run directory: %s\n' "$run_dir"
exec > >(tee "$run_dir/build.log") 2>&1

sources=(
    option_a/project_a.v
    option_a/controller_a.v
    option_a/activation_buffer_a.v
    option_a/mac_pe_a.v
    option_a/mac_array_a.v
    baseline/weight_buffer.v
)
floorplan=tt/tech/gf180mcuD/def/tt_block_4x4_pgvdd.def
mkdir -p "$run_dir/src/option_a" "$run_dir/src/baseline" "$run_dir/$(dirname -- "$floorplan")" "$run_dir/synthesis"
cp src/config.json "$run_dir/src/"
cp "$floorplan" "$run_dir/$floorplan"
for source in "${sources[@]}"; do
    cp "src/$source" "$run_dir/src/$source"
done

printf 'Repository HEAD: '
git rev-parse HEAD
printf 'Tiny Tapeout support tools: '
git -C tt rev-parse HEAD

# Derive a candidate manifest from the provider metadata in a separate directory.
"$python_bin" - "$run_dir" "${sources[@]}" <<'PY'
from pathlib import Path
import sys

import yaml

run_dir = Path(sys.argv[1])
manifest = yaml.safe_load(Path("info.yaml").read_text())
project = manifest["project"]
project["top_module"] = "tt_um_edge_ai_accelerator_a"
project["source_files"] = sys.argv[2:]
assert project["tiles"] == "4x4"
(run_dir / "info.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False))
PY

cd "$run_dir"
"$python_bin" "$repo_root/tt/tt_tool.py" --pdk gf180mcuD --create-user-config
"$python_bin" - <<'PY'
import json
from pathlib import Path

import yaml

config = json.loads(Path("src/config_merged.json").read_text())
project = yaml.safe_load(Path("info.yaml").read_text())["project"]
assert config["DESIGN_NAME"] == "tt_um_edge_ai_accelerator_a"
assert config["CLOCK_PORT"] == "clk"
assert config["CLOCK_PERIOD"] * project["clock_hz"] == 1_000_000_000, "Clock period and project frequency differ"
assert config["FP_DEF_TEMPLATE"] == "dir::../tt/tech/gf180mcuD/def/tt_block_4x4_pgvdd.def"
assert config["DIE_AREA"] == "0 0 1440.32 736.96"
PY
sha256sum info.yaml src/config.json src/config_merged.json "$floorplan" "${sources[@]/#/src/}" > inputs.sha256

if [[ "${1:-}" == --prepare-only ]]; then
    exit 0
fi

command=(
    docker run --rm
    --mount "type=bind,source=$run_dir,target=/project"
    --mount "type=volume,source=$pdk_volume,target=/pdk"
    --workdir /project
    --entrypoint python3 "$image" -m librelane
    --pdk gf180mcuD --pdk-root /pdk
    --to Checker.NetlistAssignStatements
    --run-tag option-a-gf180 --force-run-dir /project/synthesis
    /project/src/config_merged.json
)
printf '%q ' "${command[@]}" > command.txt
printf '\n' >> command.txt
"${command[@]}"
docker image inspect --format '{{.Id}} {{json .RepoDigests}}' "$image" > image.txt
