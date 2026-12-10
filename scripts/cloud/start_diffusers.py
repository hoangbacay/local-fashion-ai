"""Start the existing desktop session using the verified Cloud CPU profile."""

import argparse
import tkinter as tk
from pathlib import Path

from local_fashion_ai.desktop import DesktopApp
from local_fashion_ai.desktop_session import DesktopSession
from local_fashion_ai.engines.diffusers import DiffusersRuntime, build_cloud_controller


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("prefix", "glibc", "wheel-site", "artifacts", "model"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--timeout-seconds", type=int, default=180)
    args = parser.parse_args()
    try:
        runtime = DiffusersRuntime(
            args.prefix, args.glibc, args.wheel_site, args.artifacts, args.model,
            timeout_seconds=args.timeout_seconds,
        )
    except ValueError:
        print("Invalid Cloud runtime configuration.")
        return 2
    if not runtime.available():
        print("The verified Diffusers CPU runtime is unavailable.")
        return 2
    try:
        root = tk.Tk()
    except tk.TclError:
        print("Local Fashion AI desktop requires a usable Tcl/Tk display.")
        return 2
    session = DesktopSession(
        build_cloud_controller(runtime), verified=True, job_timeout=runtime.timeout_seconds
    )
    DesktopApp(root, session)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
