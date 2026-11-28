import ast
from collections.abc import Iterator
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path
from sys import stdlib_module_names

import pytest

PACKAGE = "speech"
SOURCE = Path(__file__).resolve().parents[3] / "src" / PACKAGE
LAYERS = {
    "domain": {"domain"},
    "usecase": {"domain", "usecase"},
    "adapter": {"domain", "usecase", "adapter"},
    "controller": {"domain", "usecase", "controller"},
}


def imports(path: Path, name: str, modules: dict[str, Path]) -> Iterator[tuple[str, int]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    package_name = name if path.name == "__init__.py" else name.rpartition(".")[0]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from ((alias.name, node.lineno) for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package_name)
            for alias in node.names:
                child = f"{base}.{alias.name}"
                yield (child if child in modules else base, node.lineno)


def module_names(source: Path) -> dict[str, Path]:
    result = {}
    for path in source.rglob("*.py"):
        relative = path.relative_to(source).with_suffix("").parts
        if relative[-1] == "__init__":
            relative = relative[:-1]
        result[".".join((PACKAGE, *relative))] = path
    return result


def violations(source: Path) -> list[str]:
    found = []
    modules = module_names(source)
    graph: dict[str, set[str]] = {name: set() for name in modules}
    for name, path in modules.items():
        layer = name.split(".")[1:2]
        source_layer = layer[0] if layer else ""
        for target, line in imports(path, name, modules):
            if target in modules:
                graph[name].add(target)
            root, _, target_layer = target.partition(".")
            if source_layer in LAYERS and root == PACKAGE:
                if target_layer.partition(".")[0] not in LAYERS[source_layer]:
                    found.append(f"{name}:{line} imports {target}")
            elif source_layer in {"domain", "usecase"} and root not in stdlib_module_names:
                found.append(f"{name}:{line} imports {target}")
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as error:
        found.append(" -> ".join(error.args[1]))
    return found


def test_runtime_package_is_acyclic_and_layers_follow_the_dependency_rule() -> None:
    declared = {name.split(".")[1] for name in module_names(SOURCE) if "." in name}
    assert declared >= LAYERS.keys()
    assert violations(SOURCE) == []


@pytest.mark.parametrize(
    ("path", "source_text", "target"),
    [
        ("domain/item.py", "import fastapi\n", "fastapi"),
        (
            "usecase/port.py",
            "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from ..adapter import model\n",
            "speech.adapter",
        ),
        ("controller/__init__.py", "from speech.adapter import model\n", "speech.adapter"),
    ],
)
def test_dependency_rule_detects_forbidden_imports(
    tmp_path: Path, path: str, source_text: str, target: str
) -> None:
    module = tmp_path / path
    module.parent.mkdir()
    module.write_text(source_text, encoding="utf-8")

    assert any(message.endswith(f"imports {target}") for message in violations(tmp_path))
