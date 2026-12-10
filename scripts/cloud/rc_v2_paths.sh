# Resolve Cloud RC paths for setup, verification and launch.
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
dev=/workspace/scratch/local-fashion-ai-dev
state=/workspace/scratch/local-fashion-ai-rc-v2
stage=/workspace/scratch/lfa-rc-review-stage
prefix=/workspace/scratch/lfa-rc-review-prefix
build=/workspace/scratch/lfa-rc-bootstrap

if [[ -n "${LFA_CLOUD_ROOT:-}" ]]; then
    if [[ ! "$LFA_CLOUD_ROOT" =~ ^/workspace/scratch/lfa-cloud-clean\.[A-Za-z0-9]+$ ||
        ! -d "$LFA_CLOUD_ROOT" || ! -O "$LFA_CLOUD_ROOT" ||
        "$(realpath -e -- "$LFA_CLOUD_ROOT")" != "$LFA_CLOUD_ROOT" ||
        "$(stat -c '%a' -- "$LFA_CLOUD_ROOT")" != 700 ]]; then
        printf '%s\n' 'The isolated Cloud RC directory must be canonical, private and owned by this user.' >&2
        exit 2
    fi
    dev="$LFA_CLOUD_ROOT/dev"
    state="$LFA_CLOUD_ROOT/state"
    stage="$LFA_CLOUD_ROOT/stage"
    prefix="$LFA_CLOUD_ROOT/prefix"
    build="$LFA_CLOUD_ROOT/rust/lfa-rc-bootstrap"
    for directory in "$dev" "$state" "$stage" "$prefix" "$LFA_CLOUD_ROOT/rust" "$build"; do
        if [[ -L "$directory" ]]; then
            printf '%s\n' 'Symlinks are not permitted in isolated Cloud RC paths.' >&2
            exit 2
        fi
    done
fi
