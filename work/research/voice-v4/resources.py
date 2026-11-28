import platform
import re
import subprocess
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ResourceCounters:
    cpu_us: int
    rss_kib: int
    peak_rss_kib: int | None
    cgroup_memory_bytes: int | None


def command(*args: str) -> str:
    return subprocess.run(
        args, capture_output=True, check=True, text=True, timeout=10
    ).stdout.strip()


def parse_counters(output: str) -> ResourceCounters:
    patterns = (
        r"^usage_usec (\d+)$",
        r"^VmRSS:\s+(\d+)\s+kB$",
        r"^VmHWM:\s+(\d+)\s+kB$",
        r"^(\d+)$",
    )
    values = []
    for pattern in patterns:
        match = re.search(pattern, output, re.MULTILINE)
        if match is None:
            raise ValueError(f"Missing speech resource counter matching {pattern}")
        values.append(int(match.group(1)))
    return ResourceCounters(*values)


def counters(container: str) -> ResourceCounters:
    output = command(
        "docker",
        "exec",
        container,
        "cat",
        "/sys/fs/cgroup/cpu.stat",
        "/proc/1/status",
        "/sys/fs/cgroup/memory.current",
    )
    return parse_counters(output)


def parse_native_counters(output: str) -> ResourceCounters:
    fields = re.fullmatch(r"(?:(\d+):)?(\d+):(\d+[.]\d+)\s+(\d+)", output.strip())
    if fields is None:
        raise ValueError("Invalid macOS speech process counters")
    hours, minutes, seconds, rss = fields.groups()
    minute_us = (int(hours or "0") * 3600 + int(minutes) * 60) * 1_000_000
    cpu_us = minute_us + int(Decimal(seconds) * 1_000_000)
    return ResourceCounters(cpu_us, int(rss), None, None)


def native_counters(pid: int) -> ResourceCounters:
    return parse_native_counters(
        command("/bin/ps", "-S", "-p", str(pid), "-o", "time=", "-o", "rss=")
    )


def host() -> dict[str, str]:
    host_cpu = (
        command("sysctl", "-n", "machdep.cpu.brand_string")
        if platform.system() == "Darwin"
        else platform.processor() or platform.machine()
    )
    return {
        "host_cpu": host_cpu,
        "host_os": f"{platform.system()} {platform.release()} {platform.machine()}",
    }


def machine(container: str) -> dict[str, str]:
    return {
        **host(),
        "resource_method": "docker_cgroup_v2",
        "runtime_os": command("docker", "exec", container, "uname", "-smr"),
        "image": command(
            "docker", "inspect", "--format", "{{.Config.Image}}", container
        ),
        "image_id": command("docker", "inspect", "--format", "{{.Image}}", container),
        "docker": command("docker", "version", "--format", "{{.Server.Version}}"),
        "threads": command("docker", "exec", container, "printenv", "SPEECH_THREADS"),
    }


def native_machine(pid: int, threads: int) -> dict[str, str]:
    return {
        **host(),
        "resource_method": "native_macos_ps",
        "runtime_os": command("sw_vers", "-productVersion"),
        "speech_pid": str(pid),
        "threads": str(threads),
    }
