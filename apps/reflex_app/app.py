"""Reflex entrypoint — boots the Bunker dashboard.

Dev mode (default):
    Frontend UI on  http://127.0.0.1:8005  (Vite dev server)
    Backend events  http://127.0.0.1:8505  (Starlette + parity export)

Parity mode (``BUNKER_PARITY_MODE=1``):
    Reflex's --env prod requires frontend and backend on the same port; it
    statically exports the Next/React bundle and serves it from the Python
    backend. We bind both to 8005 so the parity test (which polls ``/`` and
    then hits ``/parity/export``) reaches a single, stable process tree.

Reflex compiles its app once on first run into ``.web/`` and reuses the
compilation on subsequent runs. The first boot can take minutes; subsequent
boots are fast.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path


def _build_cmd() -> list[str]:
    parity = os.environ.get("BUNKER_PARITY_MODE") == "1"
    if parity:
        return [
            sys.executable, "-m", "reflex", "run",
            "--env", "prod",
            "--frontend-port", "8005",
            "--backend-port", "8005",
            "--loglevel", "warning",
        ]
    return [
        sys.executable, "-m", "reflex", "run",
        "--frontend-port", "8005",
        "--backend-port", "8505",
        "--loglevel", "info",
    ]


def _attach_to_job_object(pid: int) -> None:
    """Best-effort: attach the given Windows PID (and its descendants) to a
    Job Object configured with ``KILL_ON_JOB_CLOSE`` so that when this parent
    Python exits, every spawned granian/multiprocess worker dies too.

    Reflex 0.9 launches granian, which spawns multiprocessing workers that
    keep listening on the bound ports even after the top-level Python is
    terminated. The parity test relies on ``proc.terminate()`` + ``wait``
    reaping the entire tree, so without a Job Object the test hangs.
    """
    import ctypes
    import ctypes.wintypes as wt

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    PROCESS_TERMINATE = 0x0001
    PROCESS_SET_QUOTA = 0x0100
    PROCESS_ALL_ACCESS = 0x1F0FFF

    h_proc = kernel32.OpenProcess(
        PROCESS_TERMINATE | PROCESS_SET_QUOTA, False, wt.DWORD(pid),
    )
    if not h_proc:
        return

    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        kernel32.CloseHandle(h_proc)
        return

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wt.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wt.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wt.DWORD),
            ("SchedulingClass", wt.DWORD),
        ]

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_uint64),
            ("WriteOperationCount", ctypes.c_uint64),
            ("OtherOperationCount", ctypes.c_uint64),
            ("ReadTransferCount", ctypes.c_uint64),
            ("WriteTransferCount", ctypes.c_uint64),
            ("OtherTransferCount", ctypes.c_uint64),
        ]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JobObjectExtendedLimitInformation = 9

    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    kernel32.SetInformationJobObject(
        wt.HANDLE(job),
        JobObjectExtendedLimitInformation,
        ctypes.byref(info),
        ctypes.sizeof(info),
    )
    kernel32.AssignProcessToJobObject(wt.HANDLE(job), wt.HANDLE(h_proc))
    # NB: keep ``job`` handle open for the lifetime of this process; the
    # KILL_ON_JOB_CLOSE flag fires when the LAST handle to the job closes.
    # Stash it as a module global so it survives.
    global _JOB_HANDLE  # noqa: PLW0603
    _JOB_HANDLE = job
    kernel32.CloseHandle(h_proc)


_JOB_HANDLE = None  # type: ignore[var-annotated]


def main() -> int:
    os.chdir(Path(__file__).parent)
    cmd = _build_cmd()

    if sys.platform == "win32":
        proc = subprocess.Popen(cmd)
        # Race: the child may briefly run unattached. In practice it takes
        # multiple seconds to bind a port, and AssignProcessToJobObject
        # cascades to children created AFTER the call, so any grandchildren
        # spawned by granian will also be in the job.
        try:
            _attach_to_job_object(proc.pid)
        except Exception:  # noqa: BLE001
            pass
        try:
            return proc.wait()
        except KeyboardInterrupt:
            proc.terminate()
            return proc.wait()
    else:
        proc = subprocess.Popen(cmd, start_new_session=True)

        def _forward(signum, _frame):
            try:
                os.killpg(proc.pid, signum)
            except ProcessLookupError:
                pass

        signal.signal(signal.SIGTERM, _forward)
        signal.signal(signal.SIGINT, _forward)
        return proc.wait()


if __name__ == "__main__":
    sys.exit(main())
