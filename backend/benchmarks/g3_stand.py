import json
import os
import subprocess
from pathlib import Path

import httpx

from app.domain.inference import JsonSchema

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ("docker", "compose", "--env-file", ".env", "-p", "needle-g1")
DEADLINE = 8
API = "http://127.0.0.1:8001/api/v1"


def command(*args: str, env: dict[str, str] | None = None, timeout: int = 130) -> str:
    return subprocess.check_output(args, cwd=ROOT, env=env, text=True, timeout=timeout).strip()


def journal_count() -> int:
    return int(sql("SELECT count(*) FROM search_log"))


def sql(query: str) -> str:
    return command(
        *COMPOSE,
        "exec",
        "-T",
        "postgres",
        "psql",
        "-XAt",
        "-U",
        "needle",
        "-d",
        "needle",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        query,
    )


def preflight(client: httpx.Client, provider: str, namespace: str) -> JsonSchema:
    container = command(*COMPOSE, "ps", "-q", "backend")
    state = json.loads(command("docker", "inspect", container))[0]
    assert state["Config"]["Labels"]["com.docker.compose.project"] == "needle-g1"
    assert state["State"]["Health"]["Status"] == "healthy"
    settings = dict(setting.split("=", 1) for setting in state["Config"]["Env"])
    assert settings["LANGUAGE_MODEL"] == provider
    assert settings["LANGUAGE_MODEL_CACHE_NAMESPACE"] == namespace
    assert settings["LANGUAGE_MODEL_CACHE_ONLY"] == "false"
    assert float(settings["REFINEMENT_DEADLINE_S"]) == DEADLINE
    mounted_login = next(
        mount for mount in state["Mounts"] if mount["Destination"] == "/run/host-login/provider"
    )
    assert mounted_login["Type"] == "bind" and not mounted_login["RW"]
    if provider != "none":
        command(
            *COMPOSE,
            "exec",
            "-T",
            "--user",
            "app",
            "backend",
            "test",
            "-r",
            "/run/model-session/auth.json",
        )
    assert client.get("health").raise_for_status().json() == {"status": "ok"}
    status = client.get("model-status").raise_for_status().json()["mode"]
    assert status == ("rules" if provider == "none" else "live")
    cache_constraint = sql("""
        SELECT pg_get_constraintdef(oid) FROM pg_constraint
        WHERE conrelid = 'llm_cache'::regclass AND conname = 'llm_cache_task_check'
    """)
    assert "'query_rewrite'" in cache_constraint
    return {
        "cache_constraint": cache_constraint,
        "container": container,
        "image": state["Image"],
        "project": "needle-g1",
        "api": API,
        "mode": status,
        "provider": provider,
        "cache_namespace": namespace,
        "cache_only": False,
        "login_read_only": True,
        "deadline_s": DEADLINE,
        "provider_timeout_s": float(settings["LANGUAGE_MODEL_TIMEOUT_S"]),
        "threads": int(settings["OMP_NUM_THREADS"]),
        "catalog": json.loads(
            sql("""
            SELECT jsonb_build_object(
                'sources', (SELECT jsonb_object_agg(component, digest) FROM seed_revision),
                'families', (SELECT jsonb_build_array(count(*),
                    md5(string_agg(to_jsonb(f)::text, '' ORDER BY id))) FROM family f),
                'positions', (SELECT jsonb_build_array(count(*),
                    md5(string_agg(to_jsonb(p)::text, '' ORDER BY id))) FROM position p),
                'embedding_rows', (SELECT count(*) FROM embedding),
                'dictionary', (SELECT md5(coalesce(string_agg(to_jsonb(s)::text, '' ORDER BY
                    to_jsonb(s)::text), '')) FROM synonym s),
                'migrations', (SELECT jsonb_agg(version ORDER BY version) FROM schema_migrations)
            )
        """)
        ),
    }


def start(client: httpx.Client, provider: str, namespace: str) -> JsonSchema:
    env = {
        **os.environ,
        "LANGUAGE_MODEL": provider,
        "LANGUAGE_MODEL_CACHE_NAMESPACE": namespace,
        "LANGUAGE_MODEL_CACHE_ONLY": "false",
        "REFINEMENT_DEADLINE_S": str(DEADLINE),
    }
    command(
        *COMPOSE,
        "up",
        "-d",
        "--no-deps",
        "--no-build",
        "--force-recreate",
        "--wait",
        "--wait-timeout",
        "110",
        "backend",
        env=env,
    )
    return preflight(client, provider, namespace)
