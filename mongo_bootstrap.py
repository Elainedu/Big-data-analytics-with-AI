import os
import platform
import socket
import subprocess
import time
from urllib.parse import urlparse


def _parse_host_port(uri):
    """Parse MongoDB URI and return (host, port)."""
    parsed = urlparse(uri)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 27017
    return host, port


def _is_port_open(host, port, timeout=1.0):
    """Lightweight TCP probe to check if Mongo port is reachable."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _run_powershell(script):
    """Run a short PowerShell command and capture output."""
    return subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True,
        text=True,
        timeout=20,
    )


def _find_mongo_service_name():
    """Find first Windows service whose name/display name contains Mongo."""
    result = _run_powershell(
        "$svc = Get-Service | "
        "Where-Object { $_.Name -match 'Mongo' -or $_.DisplayName -match 'Mongo' } | "
        "Sort-Object -Property Status -Descending | "
        "Select-Object -First 1; "
        "if ($svc) { $svc.Name }"
    )
    if result.returncode != 0:
        return None, (result.stderr or "").strip()

    name = (result.stdout or "").strip()
    return (name if name else None), None


def _start_service(service_name):
    """Start target Windows service."""
    result = _run_powershell(
        "Start-Service -Name '{}' -ErrorAction Stop".format(service_name)
    )
    if result.returncode == 0:
        return True, ""
    detail = ((result.stdout or "") + "\n" + (result.stderr or "")).strip()
    return False, detail


def ensure_mongodb_running_from_env(retries=12, interval=1.0):
    """
    Ensure MongoDB is reachable using env MONGODB_URI.

    Behavior:
    - If port already open: return success.
    - On Windows: try to auto-start Mongo service, then wait until port opens.
    - On non-Windows: only probe and return status.
    """
    uri = os.environ.get("MONGODB_URI", "mongodb://127.0.0.1:27017")
    host, port = _parse_host_port(uri)

    if _is_port_open(host, port):
        return True, "MongoDB is ready at {}:{}.".format(host, port)

    if platform.system().lower() != "windows":
        return False, "MongoDB is not reachable at {}:{}.".format(host, port)

    service_name, error_detail = _find_mongo_service_name()
    if not service_name:
        suffix = " {}".format(error_detail) if error_detail else ""
        return (
            False,
            "MongoDB service was not found on Windows. "
            "Install/start MongoDB service first.{}".format(suffix),
        )

    ok, start_error = _start_service(service_name)
    if not ok:
        return (
            False,
            "Failed to start MongoDB service '{}'. {}".format(
                service_name, start_error or "Unknown error."
            ),
        )

    for _ in range(retries):
        if _is_port_open(host, port):
            return (
                True,
                "MongoDB service '{}' started and is ready at {}:{}.".format(
                    service_name, host, port
                ),
            )
        time.sleep(interval)

    return (
        False,
        "MongoDB service '{}' started, but {}:{} is still unreachable.".format(
            service_name, host, port
        ),
    )


if __name__ == "__main__":
    success, message = ensure_mongodb_running_from_env()
    print(message)
    raise SystemExit(0 if success else 1)
