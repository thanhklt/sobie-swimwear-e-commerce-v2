"""Check static Python imports and common module boundary violations."""
import ast
import re
from importlib.util import resolve_name
from pathlib import Path

errors = []


def imports(node, package):
    if isinstance(node, ast.Import):
        yield from (alias.name for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        base = resolve_name("." * node.level + (node.module or ""), package)
        for alias in node.names:
            yield f"{base}.{alias.name}"


def check(path):
    parts = path.parts
    owner = parts[2] if len(parts) > 3 and parts[1] == "modules" else None
    router = owner and parts[3] in {"router.py", "routers"}
    package = ".".join(parts[:-1])

    def fail(line, message):
        errors.append(f"{path}:{line}: {message}")

    if owner and not re.fullmatch(r"[a-z_][a-z0-9_]*", path.stem):
        fail(1, "Expected snake_case filename")
    if router and parts[3] == "routers" and not path.stem.startswith(
        ("_", "storefront_", "portal_", "api_", "internal_")
    ):
        fail(1, "Invalid router prefix")

    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
        for target in imports(node, package):
            names = target.split(".")
            if owner and names[:3] == ["app", "database", "engine"]:
                fail(node.lineno, "Use the injected session factory")
            if names[:2] != ["app", "modules"]:
                continue
            if parts[1] == "shared":
                fail(node.lineno, "Shared code cannot import modules")
            elif len(names) < 3 or names[2] != owner:
                if names[3:4] != ["facade"]:
                    fail(node.lineno, f"Use the public facade for {target}")
            elif router and names[3:4] == ["repository"]:
                fail(node.lineno, "Router must call a service")
        if owner and isinstance(node, ast.Attribute) and node.attr == "state":
            if ast.unparse(node.value) in {"app", "request.app"}:
                fail(node.lineno, "Direct app.state access")
        if owner and isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "float" and re.search(
                r"price|amount|money|total|discount|shipping_fee", ast.unparse(node), re.IGNORECASE
            ):
                fail(node.lineno, "Use Decimal or integer VND for money")


for root in ("app/modules", "app/shared"):
    for source in sorted(Path(root).rglob("*.py")):
        check(source)
if errors:
    raise SystemExit("\n".join(errors))
