#!/usr/bin/env bash
# Run the verified profile on the Cloud desktop or with a synthetic fixture.
set -euo pipefail
umask 077
cd /workspace/local-fashion-ai

dev=/workspace/scratch/local-fashion-ai-dev
runtime=/workspace/scratch/lfa-rc-review-prefix
stage=/workspace/scratch/lfa-rc-review-stage
manifest_pin=$(sha256sum security/cloud-rc.rebuild-v2.json)
if [[ ! -f "$runtime/.lfa-profile" ]] ||
    [[ "$(<"$runtime/.lfa-profile")" != "$manifest_pin" ]]; then
    printf '%s\n' "Prepare the profile with scripts/cloud/setup_rc_v2.sh first." >&2
    exit 2
fi
glibc="$runtime/debian/usr/lib/x86_64-linux-gnu"
prefix="$runtime/conda"
wheel_site="$runtime/wheels"
runtime_args=(
    --prefix "$prefix" --glibc "$glibc" --wheel-site "$wheel_site"
    --artifacts "$stage/diffusers" --model "$stage/model/v1-5-pruned-emaonly.safetensors"
)
mode=${1:-desktop}
if (( $# )); then
    shift
fi
case "$mode" in
    desktop)
        /usr/bin/python3 -I -S -B \
            -c 'import runpy,sys; sys.path.insert(0,"scripts/cloud"); runpy.run_path("scripts/cloud/stage_x11_font.py",run_name="__main__")' \
            "$dev" --register
        exec "$dev/venv/bin/python" -I -B \
            -c 'import runpy,sys; sys.path.insert(0,"src"); runpy.run_path("scripts/cloud/start_diffusers.py",run_name="__main__")' \
            "$@" "${runtime_args[@]}" --timeout-seconds 300
        ;;
    smoke) target=scripts/cloud/smoke_diffusers.py ;;
    benchmark) target=scripts/cloud/quality_m7.py ;;
    *)
        printf '%s\n' "Choose desktop, smoke, or benchmark." >&2
        exit 2
        ;;
esac

private=/workspace/scratch/local-fashion-ai-rc-v2/test-home
mkdir -p "$private"
exec env -i PATH=/usr/bin:/bin HOME="$private" TMPDIR="$private" LC_ALL=C.UTF-8 \
    OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 \
    "$glibc/ld-linux-x86-64.so.2" --library-path "$glibc:$prefix/lib" \
    "$prefix/bin/python3.12" -I -S -B \
    -c 'import pathlib,runpy,sys; sys.path.insert(0,sys.argv.pop(1)); from restore_rc import offline; offline(pathlib.Path("/usr/lib/x86_64-linux-gnu/libseccomp.so.2")); sys.path[:0]=sys.argv[1:4]; sys.argv=sys.argv[4:]; runpy.run_path(sys.argv[0],run_name="__main__")' \
    "$PWD/scripts/cloud" "$PWD/src" "$prefix/lib/python3.12/site-packages" "$wheel_site" "$target" \
    "$@" "${runtime_args[@]}"
