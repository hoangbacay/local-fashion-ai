"""Synthetic Windows Job Object probe for the separately approved M7 environment."""

import ctypes as c
import os
import subprocess
import sys
import sysconfig
from ctypes import wintypes as w
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

KILL_ON_CLOSE = 0x2000
PROCESS_MEMORY = 0x100
JOB_MEMORY = 0x200
MIB = 1024**2
WAIT_TIMEOUT = 0x102
INFINITE = 0xFFFFFFFF
DWORD_PTR = c.c_size_t


class BasicLimits(c.Structure):
    _fields_ = [
        ("process_time", c.c_int64), ("job_time", c.c_int64), ("flags", w.DWORD),
        ("working_min", c.c_size_t), ("working_max", c.c_size_t), ("active", w.DWORD),
        ("affinity", DWORD_PTR), ("priority", w.DWORD), ("scheduling", w.DWORD),
    ]


class Limits(c.Structure):
    _fields_ = [
        ("basic", BasicLimits), ("io_counters", c.c_uint64 * 6),
        ("process_memory", c.c_size_t), ("job_memory", c.c_size_t),
        ("peak_process", c.c_size_t), ("peak_job", c.c_size_t),
    ]


class StartupInfo(c.Structure):
    _fields_ = [
        ("size", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR),
        ("dimensions_flags", w.DWORD * 8), ("show", w.WORD), ("reserved_size", w.WORD),
        ("reserved_data", c.c_void_p), ("stdin", w.HANDLE),
        ("stdout", w.HANDLE), ("stderr", w.HANDLE),
    ]


class ProcessInfo(c.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


def win_api():
    api = c.WinDLL("kernel32", use_last_error=True)
    specs = {
        "CreateJobObjectW": (w.HANDLE, [c.c_void_p, w.LPCWSTR]),
        "SetInformationJobObject": (w.BOOL, [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]),
        "AssignProcessToJobObject": (w.BOOL, [w.HANDLE, w.HANDLE]),
        "CreateProcessW": (
            w.BOOL,
            [w.LPCWSTR, w.LPWSTR, c.c_void_p, c.c_void_p, w.BOOL, w.DWORD,
             c.c_void_p, w.LPCWSTR, c.POINTER(StartupInfo), c.POINTER(ProcessInfo)],
        ),
        "ResumeThread": (w.DWORD, [w.HANDLE]),
        "WaitForSingleObject": (w.DWORD, [w.HANDLE, w.DWORD]),
        "TerminateJobObject": (w.BOOL, [w.HANDLE, w.UINT]),
        "TerminateProcess": (w.BOOL, [w.HANDLE, w.UINT]),
        "OpenProcess": (w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]),
        "CloseHandle": (w.BOOL, [w.HANDLE]),
        "GetExitCodeProcess": (w.BOOL, [w.HANDLE, c.POINTER(w.DWORD)]),
    }
    for name, (rtype, args) in specs.items():
        function = getattr(api, name)
        function.restype = rtype
        function.argtypes = args
    return api


def check(ok) -> None:
    if not ok:
        raise c.WinError(c.get_last_error())


def command(mode: str) -> list[str]:
    return [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--child", mode]


def child(mode: str) -> None:
    if mode == "memory":
        try:
            bytearray(256 * MIB)
        except MemoryError:
            Path("memory-limited").touch()
            return
        raise RuntimeError("Allocation unexpectedly exceeded the Job Object limit.")
    if mode == "tree":
        proc = subprocess.Popen(command("idle"), close_fds=True)
        marker = Path("child-pid.tmp")
        marker.write_text(str(proc.pid), encoding="ascii")
        marker.replace("child-pid")
    sleep(25)


def wait(api, handle, ms: int) -> int:
    value = api.WaitForSingleObject(handle, ms)
    if value not in (0, WAIT_TIMEOUT):
        raise c.WinError(c.get_last_error())
    return value


def verify_tree(api, job, process, directory: Path, mode: str) -> None:
    ready = directory / "child-pid"
    limit = monotonic() + 8
    while not ready.is_file() and monotonic() < limit:
        sleep(0.05)
    if not ready.is_file() or wait(api, process, 0) != WAIT_TIMEOUT:
        raise RuntimeError("Worker tree was not active at the test boundary.")
    grandchild = api.OpenProcess(0x00100000, False, int(ready.read_text(encoding="ascii")))
    check(grandchild)
    try:
        if mode == "timeout" and wait(api, process, 250) != WAIT_TIMEOUT:
            raise RuntimeError("Worker exited before the timeout probe.")
        check(api.TerminateJobObject(job, 2))
        if wait(api, process, 5000) != 0 or wait(api, grandchild, 5000) != 0:
            raise RuntimeError("The worker or a descendant survived cleanup.")
    finally:
        check(api.CloseHandle(grandchild))


def probe(mode: str, project_temp: Path) -> None:
    api = win_api()
    with TemporaryDirectory(prefix="lfa-job-probe-", dir=project_temp) as folder:
        directory = Path(folder)
        job = api.CreateJobObjectW(None, None)
        check(job)
        process = ProcessInfo()
        try:
            limits = Limits()
            limits.basic.flags = KILL_ON_CLOSE | PROCESS_MEMORY | JOB_MEMORY
            limits.process_memory = 128 * MIB
            limits.job_memory = 224 * MIB
            check(api.SetInformationJobObject(job, 9, c.byref(limits), c.sizeof(limits)))
            startup = StartupInfo()
            startup.size = c.sizeof(startup)
            args = c.create_unicode_buffer(subprocess.list2cmdline(command(
                "memory" if mode == "memory" else "tree",
            )))
            environment = c.create_unicode_buffer(
                "SystemRoot=" + os.environ["SystemRoot"] + "\x00" + f"TEMP={directory}\x00"
                + f"TMP={directory}\x00"
            )
            flags = 0x00000004 | 0x00000400 | 0x08000000
            check(api.CreateProcessW(
                sys.executable, args, None, None, False, flags, environment, str(directory),
                c.byref(startup), c.byref(process),
            ))
            if not api.AssignProcessToJobObject(job, process.process):
                error = c.get_last_error()
                check(api.TerminateProcess(process.process, 1))
                wait(api, process.process, 5000)
                raise c.WinError(error)
            if api.ResumeThread(process.thread) == INFINITE:
                raise c.WinError(c.get_last_error())
            if mode == "memory":
                code = w.DWORD()
                if wait(api, process.process, 8000) != 0:
                    raise RuntimeError("The worker memory limit probe timed out.")
                check(api.GetExitCodeProcess(process.process, c.byref(code)))
                if code.value != 0 or not (directory / "memory-limited").is_file():
                    raise RuntimeError("The worker address commitment limit was not verified.")
            else:
                verify_tree(api, job, process.process, directory, mode)
        finally:
            if job:
                check(api.CloseHandle(job))
            for handle in (process.thread, process.process):
                if handle:
                    check(api.CloseHandle(handle))
    print(f"Windows Job Object {mode}: PASS")


def main() -> int:
    if sys.platform != "win32" or sysconfig.get_platform() != "win-amd64":
        print("Windows x64 is required for the Job Object probes.", file=sys.stderr)
        return 2
    if len(sys.argv) == 3 and sys.argv[1] == "--child" and sys.argv[2] in (
        "memory", "tree", "idle",
    ):
        child(sys.argv[2])
        return 0
    if len(sys.argv) != 2:
        print("Pass an existing private temporary directory under the project.", file=sys.stderr)
        return 2
    root = Path(__file__).resolve().parents[2]
    output = Path(sys.argv[1]).resolve(strict=True)
    if not output.is_dir() or root not in output.parents:
        print("The temporary directory must be inside the project.", file=sys.stderr)
        return 2
    for mode in ("memory", "timeout", "cancel"):
        probe(mode, output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
