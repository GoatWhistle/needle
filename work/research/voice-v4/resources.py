import platform
import re
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceCounters:
    cpu_us: int
    rss_kib: int
    peak_rss_kib: int
    cgroup_memory_bytes: int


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


def machine(container: str) -> dict[str, str]:
    host_cpu = (
        command("sysctl", "-n", "machdep.cpu.brand_string")
        if platform.system() == "Darwin"
        else platform.processor() or platform.machine()
    )
    return {
        "host_cpu": host_cpu,
        "host_os": f"{platform.system()} {platform.release()} {platform.machine()}",
        "runtime_os": command("docker", "exec", container, "uname", "-smr"),
        "image": command(
            "docker", "inspect", "--format", "{{.Config.Image}}", container
        ),
        "image_id": command("docker", "inspect", "--format", "{{.Image}}", container),
        "docker": command("docker", "version", "--format", "{{.Server.Version}}"),
        "threads": command("docker", "exec", container, "printenv", "SPEECH_THREADS"),
    }
