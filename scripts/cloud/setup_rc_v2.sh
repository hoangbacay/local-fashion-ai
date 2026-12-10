#!/usr/bin/env bash
# Prepare the verified Cloud CPU profile after the development install.
set -euo pipefail
umask 077
cd /workspace/local-fashion-ai

dev=/workspace/scratch/local-fashion-ai-dev
state=/workspace/scratch/local-fashion-ai-rc-v2
stage=/workspace/scratch/lfa-rc-review-stage
prefix=/workspace/scratch/lfa-rc-review-prefix
build=/workspace/scratch/lfa-rc-bootstrap
cache="$state/download-cache"
manifest=security/cloud-rc.rebuild-v2.json
mkdir -p "$state"
exec 9>"$state/setup.lock"
flock 9

run_tool() {
    local python="$1"
    shift
    "$python" -I -S -B \
        -c 'import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name="__main__")' \
        "$PWD/scripts/cloud" "$@"
}

stage_status=0
run_tool /usr/bin/python3 scripts/cloud/stage_rc.py "$stage" --rebuild-v2 || stage_status=$?
if [[ "$stage_status" == 2 ]]; then
    pillow=pillow-13.0.0-cp312-cp312-linux_x86_64.whl
    if [[ ! -e "$stage/wheels/$pillow" ]]; then
        ln "$dev/$pillow" "$stage/wheels/$pillow"
    fi
    stage_status=0
    run_tool /usr/bin/python3 scripts/cloud/stage_rc.py "$stage" --rebuild-v2 || stage_status=$?
    if [[ "$stage_status" == 2 ]]; then
        run_tool python3 scripts/cloud/rebuild_rc_rust.py "$build" "$cache" --rebuild-v2
        output=$(mktemp -d "$state/repack.XXXXXX")
        run_tool python3 scripts/cloud/repack_rc_rust.py "$build" "$cache" "$output/wheels" \
            --rebuild-v2
        for wheel in "$output/wheels/"*.whl; do
            name=${wheel##*/}
            if [[ ! -e "$stage/wheels/$name" ]]; then
                ln "$wheel" "$stage/wheels/$name"
            fi
        done
    elif [[ "$stage_status" != 0 ]]; then
        exit "$stage_status"
    fi
elif [[ "$stage_status" != 0 ]]; then
    exit "$stage_status"
fi

manifest_pin=$(sha256sum "$manifest")
if [[ -d "$prefix" ]]; then
    if [[ ! -f "$prefix/.lfa-profile" ]] ||
        [[ "$(<"$prefix/.lfa-profile")" != "$manifest_pin" ]]; then
        printf '%s\n' "Move the previous prefix aside before assembling the verified profile." >&2
        exit 2
    fi
    /usr/bin/python3 -I -S -B scripts/cloud/restore_rc.py "$stage" --rebuild-v2
else
    /usr/bin/python3 -I -S -B scripts/cloud/restore_rc.py "$stage" --rebuild-v2 --assemble "$prefix"
    printf '%s\n' "$manifest_pin" > "$prefix/.lfa-profile"
fi
