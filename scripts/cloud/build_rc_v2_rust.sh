#!/usr/bin/env bash
# Compile at the frozen logical path without moving a retained build.
set -euo pipefail
umask 077
source "$(dirname -- "${BASH_SOURCE[0]}")/rc_v2_paths.sh"
: "${LFA_CLOUD_ROOT:?Choose an isolated Cloud RC directory first.}"

cache="$state/download-cache"
mkdir -p "$LFA_CLOUD_ROOT/rust" "$state"
exec 8>"$state/rust-build.lock"
flock 8
if [[ -f "$state/rust-built" ]]; then
    exit 0
fi
python=$(realpath -- "$(command -v python3)")
python_home=$(dirname -- "$(dirname -- "$python")")
invoke='import runpy,sys; sys.path.insert(0,"scripts/cloud"); runpy.run_path("scripts/cloud/rebuild_rc_rust.py",run_name="__main__")'
docker=(env -u DOCKER_HOST -u DOCKER_CONTEXT -u DOCKER_TLS -u DOCKER_TLS_VERIFY
    -u DOCKER_CERT_PATH docker --host=unix:///var/run/docker.sock)
"${docker[@]}" info --format '{{json .SecurityOptions}}' | /usr/bin/python3 -I -S -B -c \
    'import json,sys; sys.exit("name=rootless" not in json.load(sys.stdin))'

if [[ ! -f "$state/rust-prepared" ]]; then
    "$python" -I -S -B -c "$invoke" "$build" "$cache" --rebuild-v2 --prepare-only
    touch "$state/rust-prepared"
fi

# Empty local image, with Debian's merged-/usr symlinks and no pulled layers.
image=$(mktemp -d "$state/build-image.XXXXXX")
trap 'rm -rf -- "$image"' EXIT
ln -s usr/lib "$image/lib"
ln -s usr/lib64 "$image/lib64"
ln -s usr/bin "$image/bin"
image_id=$(tar -C "$image" -cf - . | "${docker[@]}" import -)
trap '"${docker[@]}" image rm "$image_id" >/dev/null; rm -rf -- "$image"' EXIT

"${docker[@]}" run --rm --pull=never --network none --read-only --cap-drop ALL \
    --security-opt no-new-privileges --user "$(id -u):$(id -g)" --cpus 4 \
    --tmpfs /tmp:rw,nosuid,nodev,size=512m \
    --mount type=bind,src=/usr,dst=/usr,readonly \
    --mount type=bind,src=/etc/alternatives,dst=/etc/alternatives,readonly \
    --mount "type=bind,src=$python_home,dst=$python_home,readonly" \
    --mount "type=bind,src=$PWD/scripts/cloud,dst=$PWD/scripts/cloud,readonly" \
    --mount "type=bind,src=$PWD/security,dst=$PWD/security,readonly" \
    --mount "type=bind,src=$build,dst=/workspace/scratch/lfa-rc-bootstrap" \
    --mount "type=bind,src=$cache,dst=$cache,readonly" \
    --workdir "$PWD" "$image_id" "$python" -I -S -B -c "$invoke" \
    /workspace/scratch/lfa-rc-bootstrap "$cache" --rebuild-v2 --compile-only
touch "$state/rust-built"
