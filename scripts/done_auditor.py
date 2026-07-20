#!/usr/bin/env python3
"""Bootstrap project docs and enforce Done Auditor session synchronization."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REQUIRED_DOCS = (
    "ARCHITECTURE.md",
    "DECISIONS.md",
    "PROJECT_STATUS.md",
    "ROADMAP.md",
)
CONFIG_DIR = ".done-auditor"
CONFIG_FILE = "config.json"
AGENTS_START = "<!-- done-auditor:start -->"
AGENTS_END = "<!-- done-auditor:end -->"
HOOK_MARKER = "done_auditor_hook.py"
MAX_CONTEXT_CHARS = 15_000
SUPPORTED_LOCALES = ("en", "zh-CN")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def git_root(start: Path) -> Path | None:
    result = run(["git", "rev-parse", "--show-toplevel"], start)
    if result.returncode == 0 and result.stdout.strip():
        return Path(result.stdout.strip()).resolve()
    return None


def resolve_root(value: str | None = None, cwd: str | None = None) -> Path:
    start = Path(value or cwd or os.getcwd()).expanduser().resolve()
    if start.is_file():
        start = start.parent
    root = git_root(start)
    if root:
        return root
    for candidate in (start, *start.parents):
        if (candidate / ".codex").exists() or (candidate / "AGENTS.md").exists():
            return candidate
    return start


def safe_relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def write_json(path: Path, value: Any) -> None:
    atomic_write(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def config_path(root: Path) -> Path:
    return root / CONFIG_DIR / CONFIG_FILE


def load_config(root: Path) -> dict[str, Any]:
    value = read_json(config_path(root), {})
    return value if isinstance(value, dict) else {}


def runtime_dir(root: Path) -> Path:
    if git_root(root):
        result = run(["git", "rev-parse", "--git-path", "done-auditor"], root)
        if result.returncode == 0 and result.stdout.strip():
            path = Path(result.stdout.strip())
            return path if path.is_absolute() else (root / path).resolve()
    return root / CONFIG_DIR / "runtime"


def state_path(root: Path, session_id: str) -> Path:
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "-", session_id or "unknown")[:120]
    return runtime_dir(root) / f"session-{safe_id}.json"


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return "missing"
    return digest.hexdigest()


def project_name(root: Path, plan_text: str) -> str:
    match = re.search(r"^#\s+(.+)$", plan_text, re.MULTILINE)
    if match:
        title = re.sub(
            r"\s*[-—–：:]\s*((initial\s+)?(plan|prd|specification|spec)|初始计划|产品需求文档|需求文档|规格说明|项目计划|计划)$",
            "",
            match.group(1),
            flags=re.I,
        )
        return title.strip()
    return root.name.replace("-", " ").replace("_", " ").title()


def plan_excerpt(plan_text: str, limit: int = 1400) -> str:
    lines: list[str] = []
    in_fence = False
    for raw in plan_text.splitlines():
        line = raw.strip()
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not line or line.startswith("<!--"):
            continue
        if line.startswith("#") or line.startswith(("- ", "* ")) or len(lines) < 4:
            lines.append(line)
        if len("\n".join(lines)) >= limit:
            break
    excerpt = "\n".join(lines).strip()
    return excerpt[:limit] or "The authoritative plan does not yet contain a readable summary."


def plan_headings(plan_text: str, limit: int = 10) -> list[str]:
    headings = []
    for match in re.finditer(r"^#{1,4}\s+(.+?)\s*$", plan_text, re.MULTILINE):
        value = match.group(1).strip()
        if value and value not in headings:
            headings.append(value)
        if len(headings) >= limit:
            break
    return headings


def discover_plans(root: Path) -> list[Path]:
    excluded = {name.lower() for name in REQUIRED_DOCS}
    excluded.update({"agents.md", "decisions.md", "architecture.md", "project_status.md", "roadmap.md"})
    candidates: dict[Path, int] = {}
    patterns = (
        "*.md",
        "docs/*.md",
        "docs/plans/*.md",
        "docs/specs/*.md",
        "specs/*.md",
        "plans/*.md",
    )
    for pattern in patterns:
        for path in root.glob(pattern):
            if not path.is_file() or path.name.lower() in excluded:
                continue
            lowered = path.name.lower()
            score = 0
            if "prd" in lowered:
                score += 50
            if "spec" in lowered:
                score += 40
            if "plan" in lowered:
                score += 30
            if lowered in {"prd.md", "spec.md", "plan.md", "product.md"}:
                score += 30
            if "docs/plans" in path.as_posix():
                score += 10
            if score:
                candidates[path.resolve()] = max(score, candidates.get(path.resolve(), 0))
    return [item[0] for item in sorted(candidates.items(), key=lambda item: (-item[1], item[0].as_posix()))]


def resolve_plan(root: Path, explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_absolute():
            path = root / path
        path = path.resolve()
        if not path.is_file():
            raise SystemExit(f"Plan document not found: {path}")
        return path
    configured = load_config(root).get("plan_document")
    if configured:
        path = Path(configured)
        if not path.is_absolute():
            path = root / path
        if path.is_file():
            return path.resolve()
    candidates = discover_plans(root)
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise SystemExit(
            "No initial spec/PRD/plan document found. Create one first or pass --plan PATH."
        )
    rendered = "\n".join(f"  - {safe_relative(path, root)}" for path in candidates[:12])
    raise SystemExit(f"Multiple plan documents found. Select one with --plan PATH:\n{rendered}")


def resolve_locale(root: Path, requested: str | None) -> str:
    locale = requested or load_config(root).get("locale") or "en"
    if locale not in SUPPORTED_LOCALES:
        raise SystemExit(f"Unsupported locale: {locale}. Choose one of: {', '.join(SUPPORTED_LOCALES)}")
    return locale


def template_dir(locale: str = "en") -> Path:
    base = Path(__file__).resolve().parent.parent / "assets" / "templates"
    return base if locale == "en" else base / locale


def render_template(name: str, replacements: dict[str, str], locale: str = "en") -> str:
    path = template_dir(locale) / name
    if not path.is_file():
        raise SystemExit(f"Missing bundled template: {path}")
    content = path.read_text(encoding="utf-8")
    for key, value in replacements.items():
        content = content.replace("{{" + key + "}}", value)
    return content


def required_doc_state(root: Path) -> dict[str, dict[str, Any]]:
    state: dict[str, dict[str, Any]] = {}
    for name in REQUIRED_DOCS:
        path = root / name
        state[name] = {
            "exists": path.is_file(),
            "sha256": file_hash(path),
            "mtime_ns": path.stat().st_mtime_ns if path.exists() else None,
        }
    return state


def cmd_new_plan(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    locale = resolve_locale(root, args.locale)
    destination = root / (args.output or "PLAN.md")
    if destination.exists() and not args.force:
        raise SystemExit(f"Refusing to overwrite existing plan: {destination}")
    content = render_template(
        "INITIAL_PLAN.md",
        {
            "PROJECT_NAME": args.title or root.name,
            "TODAY": datetime.now().date().isoformat(),
        },
        locale,
    )
    atomic_write(destination, content)
    print(destination)
    return 0


def cmd_bootstrap(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    locale = resolve_locale(root, args.locale)
    plan = resolve_plan(root, args.plan)
    plan_text = plan.read_text(encoding="utf-8")
    name = project_name(root, plan_text)
    headings = plan_headings(plan_text)
    heading_fallback = "- 从计划中定义第一个里程碑" if locale == "zh-CN" else "- Define the first milestone from the plan"
    replacements = {
        "PROJECT_NAME": name,
        "PLAN_PATH": safe_relative(plan, root),
        "TODAY": datetime.now().date().isoformat(),
        "PLAN_EXCERPT": plan_excerpt(plan_text),
        "PLAN_HEADINGS": "\n".join(f"- {heading}" for heading in headings) or heading_fallback,
    }
    created: list[str] = []
    preserved: list[str] = []
    for document in REQUIRED_DOCS:
        destination = root / document
        if destination.exists() and not args.force:
            preserved.append(document)
            continue
        atomic_write(destination, render_template(document, replacements, locale))
        created.append(document)

    config = load_config(root)
    config.update(
        {
            "version": 1,
            "locale": locale,
            "plan_document": safe_relative(plan, root),
            "required_documents": list(REQUIRED_DOCS),
            "bootstrapped_at": config.get("bootstrapped_at") or now_iso(),
            "updated_at": now_iso(),
        }
    )
    write_json(config_path(root), config)
    print(json.dumps({"root": str(root), "plan": str(plan), "created": created, "preserved": preserved}, indent=2))
    return 0


def replace_managed_block(existing: str, block: str) -> str:
    block_pattern = re.compile(
        re.escape(AGENTS_START) + r".*?" + re.escape(AGENTS_END),
        re.DOTALL,
    )
    if block_pattern.search(existing):
        return block_pattern.sub(block, existing).rstrip() + "\n"
    separator = "\n\n" if existing.strip() else ""
    return existing.rstrip() + separator + block + "\n"


def agents_block(locale: str = "en") -> str:
    if locale == "zh-CN":
        return f"""{AGENTS_START}
## Done Auditor

- 将 `.done-auditor/config.json` 中配置的初始 spec/PRD/plan 视为产品事实来源。
- 开始工作前，先阅读 `PROJECT_STATUS.md`、`ROADMAP.md`、`ARCHITECTURE.md`、`DECISIONS.md` 以及已配置的计划文档，再作判断。
- 声称完成前，检查差异，将需求映射到验收证据，运行相关验证，并解决或如实披露每一项失败检查。
- 发生实质性变更后必须更新 `PROJECT_STATUS.md`；结构变化更新 `ARCHITECTURE.md`；长期有效的取舍追加到 `DECISIONS.md`；优先级或里程碑变化更新 `ROADMAP.md`；只有产品范围或验收标准变化时才修改初始计划。
- 文档完成语义同步后，运行 `python3 \"$(git rev-parse --show-toplevel 2>/dev/null || pwd)/.codex/hooks/{HOOK_MARKER}\" mark-synced --updated <逗号分隔的文档> --summary \"<完成结果>\" --verification \"<已运行检查>\"`。
- 必需检查未运行或失败时，绝不能标记为已验证；应如实报告 `PARTIAL` 或 `BLOCKED` 及缺失证据。
{AGENTS_END}"""
    return f"""{AGENTS_START}
## Done Auditor

- Treat the initial spec/PRD/plan configured in `.done-auditor/config.json` as product authority.
- At the start of work, read `PROJECT_STATUS.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `DECISIONS.md`, and the configured plan before making assumptions.
- Before claiming completion, inspect the diff, map the request to acceptance evidence, run relevant verification, and resolve or disclose every failed check.
- After material work, always update `PROJECT_STATUS.md`. Update `ARCHITECTURE.md` for structural changes, append `DECISIONS.md` for durable choices, update `ROADMAP.md` when priorities or milestones change, and revise the initial plan only when product scope or acceptance criteria change.
- After the documents are semantically synchronized, run `python3 \"$(git rev-parse --show-toplevel 2>/dev/null || pwd)/.codex/hooks/{HOOK_MARKER}\" mark-synced --updated <comma-separated-docs> --summary \"<completed outcome>\" --verification \"<checks run>\"`.
- Never mark work verified when required checks did not run or failed. Report `PARTIAL` or `BLOCKED` with the missing evidence.
{AGENTS_END}"""


def hook_entry(event: str) -> dict[str, Any]:
    action = "hook-session-start" if event == "SessionStart" else "hook-stop"
    command = (
        'python3 "$(git rev-parse --show-toplevel 2>/dev/null || pwd)/.codex/hooks/'
        + HOOK_MARKER
        + f'" {action}'
    )
    entry: dict[str, Any] = {
        "hooks": [
            {
                "type": "command",
                "command": command,
                "commandWindows": f"py -3 .codex\\hooks\\{HOOK_MARKER} {action}",
                "timeout": 30,
                "statusMessage": "Loading project progress" if event == "SessionStart" else "Checking completion evidence",
            }
        ]
    }
    if event == "SessionStart":
        entry["matcher"] = "startup|resume|clear|compact"
    return entry


def merge_hooks(path: Path) -> None:
    data = read_json(path, {})
    if not isinstance(data, dict):
        raise SystemExit(f"Expected a JSON object in {path}")
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise SystemExit(f"Expected 'hooks' to be an object in {path}")
    for event in ("SessionStart", "Stop"):
        entries = hooks.setdefault(event, [])
        if not isinstance(entries, list):
            raise SystemExit(f"Expected hooks.{event} to be an array in {path}")
        entries[:] = [entry for entry in entries if HOOK_MARKER not in json.dumps(entry)]
        entries.append(hook_entry(event))
    data.setdefault("description", "Project lifecycle hooks, including Done Auditor synchronization.")
    write_json(path, data)


def ensure_gitignore(root: Path) -> None:
    path = root / ".gitignore"
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    entry = ".done-auditor/runtime/"
    if entry not in existing.splitlines():
        separator = "\n" if existing and not existing.endswith("\n") else ""
        atomic_write(path, existing + separator + entry + "\n")


def cmd_install(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    locale = resolve_locale(root, args.locale)
    try:
        plan = resolve_plan(root, args.plan)
    except SystemExit:
        if all((root / name).is_file() for name in REQUIRED_DOCS) and load_config(root).get("plan_document"):
            plan = None
        else:
            raise
    if plan is not None:
        bootstrap_args = argparse.Namespace(root=str(root), plan=str(plan), force=False, locale=locale)
        cmd_bootstrap(bootstrap_args)

    hook_destination = root / ".codex" / "hooks" / HOOK_MARKER
    hook_destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(__file__).resolve(), hook_destination)
    hook_destination.chmod(0o755)
    merge_hooks(root / ".codex" / "hooks.json")

    agents_path = root / "AGENTS.md"
    existing_agents = agents_path.read_text(encoding="utf-8") if agents_path.exists() else ""
    atomic_write(agents_path, replace_managed_block(existing_agents, agents_block(locale)))
    ensure_gitignore(root)

    config = load_config(root)
    config["locale"] = locale
    config["installed_at"] = now_iso()
    config["hook_script"] = safe_relative(hook_destination, root)
    write_json(config_path(root), config)
    print(
        json.dumps(
            {
                "root": str(root),
                "installed": [
                    safe_relative(hook_destination, root),
                    ".codex/hooks.json",
                    "AGENTS.md",
                ],
                "next": "Trust the project and review the hooks with /hooks before starting a new session.",
            },
            indent=2,
        )
    )
    return 0


def git_snapshot(root: Path) -> dict[str, Any]:
    if not git_root(root):
        entries: list[tuple[str, int, int]] = []
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            relative = safe_relative(path, root)
            if relative.startswith((".done-auditor/runtime/", ".codex/hooks/")):
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            entries.append((relative, stat.st_size, stat.st_mtime_ns))
            if len(entries) >= 2000:
                break
        digest = hashlib.sha256(json.dumps(sorted(entries)).encode()).hexdigest()
        return {"git": False, "fingerprint": digest, "files": len(entries)}

    head = run(["git", "rev-parse", "HEAD"], root)
    status = run(["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"], root)
    paths: list[str] = []
    raw = status.stdout.split("\0")
    for entry in raw:
        if not entry:
            continue
        path = entry[3:] if len(entry) > 3 else entry
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        if path.startswith((".done-auditor/runtime/", ".git/")):
            continue
        paths.append(path)
    digest = hashlib.sha256()
    digest.update((head.stdout.strip() if head.returncode == 0 else "no-head").encode())
    for relative in sorted(set(paths)):
        digest.update(relative.encode())
        digest.update(file_hash(root / relative).encode())
    return {
        "git": True,
        "head": head.stdout.strip() if head.returncode == 0 else None,
        "changed_paths": sorted(set(paths)),
        "fingerprint": digest.hexdigest(),
    }


def doc_excerpt(path: Path, limit: int) -> str:
    if not path.is_file():
        return f"[missing: {path.name}]"
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) <= limit:
        return text
    return text[: int(limit * 0.75)] + "\n...\n" + text[-int(limit * 0.25) :]


def build_context(root: Path, config: dict[str, Any], snapshot: dict[str, Any]) -> str:
    plan_value = config.get("plan_document")
    plan = Path(plan_value) if plan_value else None
    if plan and not plan.is_absolute():
        plan = root / plan
    sections = [
        "DONE AUDITOR PROJECT CONTEXT",
        f"Project root: {root}",
        f"Authoritative plan: {plan_value or '[not configured]'}",
        f"Workspace snapshot: {json.dumps(snapshot, ensure_ascii=False)}",
        "",
        "PROJECT_STATUS.md",
        doc_excerpt(root / "PROJECT_STATUS.md", 5000),
        "",
        "ROADMAP.md",
        doc_excerpt(root / "ROADMAP.md", 3000),
        "",
        "ARCHITECTURE.md",
        doc_excerpt(root / "ARCHITECTURE.md", 2200),
        "",
        "DECISIONS.md",
        doc_excerpt(root / "DECISIONS.md", 2200),
    ]
    if plan:
        sections.extend(["", str(plan_value), doc_excerpt(plan, 2500)])
    sections.extend(
        [
            "",
            "Mandatory completion rule: before the final response after material work, run the Done Auditor workflow, update affected project documents, then run mark-synced.",
        ]
    )
    return "\n".join(sections)[:MAX_CONTEXT_CHARS]


def read_hook_input() -> dict[str, Any]:
    try:
        value = json.load(sys.stdin)
        return value if isinstance(value, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def hook_output(**values: Any) -> None:
    payload = {("continue" if key == "continue_" else key): value for key, value in values.items()}
    print(json.dumps(payload, ensure_ascii=False))


def cmd_hook_session_start(args: argparse.Namespace) -> int:
    payload = read_hook_input()
    root = resolve_root(args.root, payload.get("cwd"))
    session_id = str(payload.get("session_id") or "unknown")
    config = load_config(root)
    missing = [name for name in REQUIRED_DOCS if not (root / name).is_file()]
    if not config or missing:
        message = (
            "Done Auditor is installed but project documentation is incomplete. "
            f"Missing: {', '.join(missing) or 'configuration'}. "
            "Before material work, use $done-auditor to select the initial spec/PRD/plan and run bootstrap."
        )
        hook_output(continue_=True, systemMessage=message)
        return 0

    snapshot = git_snapshot(root)
    path = state_path(root, session_id)
    previous = read_json(path, {})
    state = previous if isinstance(previous, dict) else {}
    if not state or state.get("synced_at"):
        plan_value = config.get("plan_document")
        plan_path = Path(plan_value) if plan_value else None
        if plan_path and not plan_path.is_absolute():
            plan_path = root / plan_path
        state = {
            "session_id": session_id,
            "started_at": now_iso(),
            "start_snapshot": snapshot,
            "start_docs": required_doc_state(root),
            "start_plan": {
                "path": plan_value,
                "sha256": file_hash(plan_path) if plan_path else "missing",
            },
        }
    state["last_context_at"] = now_iso()
    state["last_start_source"] = payload.get("source") or payload.get("start_source")
    write_json(path, state)
    hook_output(continue_=True, systemMessage=build_context(root, config, snapshot))
    return 0


def latest_session_state(root: Path) -> tuple[Path | None, dict[str, Any]]:
    directory = runtime_dir(root)
    if not directory.exists():
        return None, {}
    candidates = sorted(directory.glob("session-*.json"), key=lambda path: path.stat().st_mtime_ns, reverse=True)
    if not candidates:
        return None, {}
    return candidates[0], read_json(candidates[0], {})


def session_state(root: Path, session_id: str | None) -> tuple[Path | None, dict[str, Any]]:
    if session_id:
        path = state_path(root, session_id)
        if path.exists():
            return path, read_json(path, {})
    return latest_session_state(root)


def audit_result(root: Path, state: dict[str, Any]) -> dict[str, Any]:
    config = load_config(root)
    missing = [name for name in REQUIRED_DOCS if not (root / name).is_file()]
    plan_value = config.get("plan_document")
    plan_exists = False
    if plan_value:
        plan = Path(plan_value)
        if not plan.is_absolute():
            plan = root / plan
        plan_exists = plan.is_file()
    current = git_snapshot(root)
    start_fingerprint = (state.get("start_snapshot") or {}).get("fingerprint")
    changed = bool(start_fingerprint and current.get("fingerprint") != start_fingerprint)
    changed_paths = current.get("changed_paths", [])
    changed_docs = [path for path in changed_paths if Path(path).name in REQUIRED_DOCS or path == plan_value]
    code_paths = [path for path in changed_paths if path not in changed_docs]
    return {
        "root": str(root),
        "plan_document": plan_value,
        "plan_exists": plan_exists,
        "missing_documents": missing,
        "workspace_changed_since_session_start": changed,
        "changed_paths": changed_paths,
        "changed_project_documents": changed_docs,
        "changed_non_document_paths": code_paths,
        "marked_synced": state.get("synced_fingerprint") == current.get("fingerprint"),
        "ready_for_semantic_review": not missing and plan_exists,
        "required_next_step": (
            "Verify acceptance evidence, update affected documents, and run mark-synced."
            if changed
            else "No workspace change detected; report verification honestly."
        ),
    }


def cmd_audit(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    _, state = session_state(root, args.session_id)
    result = audit_result(root, state)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["missing_documents"] or not result["plan_exists"] else 0


def parse_updated(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def cmd_mark_synced(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    path, state = session_state(root, args.session_id)
    if path is None:
        raise SystemExit("No active Done Auditor session state. Start a new session or run hook-session-start first.")
    missing = [name for name in REQUIRED_DOCS if not (root / name).is_file()]
    if missing:
        raise SystemExit(f"Cannot mark synchronized; missing: {', '.join(missing)}")
    updated = parse_updated(args.updated)
    unknown = [name for name in updated if name not in REQUIRED_DOCS and name != load_config(root).get("plan_document")]
    if unknown:
        raise SystemExit(f"Unknown project documents in --updated: {', '.join(unknown)}")
    current = git_snapshot(root)
    changed = current.get("fingerprint") != (state.get("start_snapshot") or {}).get("fingerprint")
    if changed and "PROJECT_STATUS.md" not in updated:
        raise SystemExit("PROJECT_STATUS.md must be updated after material workspace changes.")
    unchanged: list[str] = []
    start_docs = state.get("start_docs") or {}
    plan_document = load_config(root).get("plan_document")
    for name in updated:
        path_to_check = root / name
        if name in start_docs:
            previous_hash = (start_docs.get(name) or {}).get("sha256")
        elif name == plan_document:
            previous_hash = (state.get("start_plan") or {}).get("sha256")
        else:
            previous_hash = None
        if previous_hash and file_hash(path_to_check) == previous_hash:
            unchanged.append(name)
    if changed and unchanged:
        raise SystemExit(
            "Documents listed in --updated did not change during this session: " + ", ".join(unchanged)
        )
    state.update(
        {
            "synced_at": now_iso(),
            "synced_fingerprint": current.get("fingerprint"),
            "updated_documents": updated,
            "summary": args.summary,
            "verification": args.verification,
            "sync_docs": required_doc_state(root),
        }
    )
    write_json(path, state)
    write_json(
        runtime_dir(root) / "last-sync.json",
        {
            "session_id": state.get("session_id"),
            "synced_at": state["synced_at"],
            "updated_documents": updated,
            "summary": args.summary,
            "verification": args.verification,
            "fingerprint": current.get("fingerprint"),
        },
    )
    print(json.dumps({"status": "synced", "updated": updated, "fingerprint": current.get("fingerprint")}, indent=2))
    return 0


def cmd_hook_stop(args: argparse.Namespace) -> int:
    payload = read_hook_input()
    root = resolve_root(args.root, payload.get("cwd"))
    session_id = str(payload.get("session_id") or "")
    _, state = session_state(root, session_id)
    if not state:
        hook_output(continue_=True)
        return 0
    result = audit_result(root, state)
    if not result["workspace_changed_since_session_start"]:
        hook_output(continue_=True)
        return 0
    if result["marked_synced"]:
        hook_output(continue_=True)
        return 0
    changed = ", ".join(result["changed_non_document_paths"][:8]) or "workspace files"
    message = (
        "Done Auditor detected material changes that have not been synchronized with project documentation "
        f"({changed}). Before ending this turn: verify the requested outcome, update PROJECT_STATUS.md and any "
        "affected ARCHITECTURE.md, DECISIONS.md, ROADMAP.md, or initial plan, then run the local "
        "done_auditor_hook.py mark-synced command. Do not claim VERIFIED while checks are missing or failing."
    )
    hook_output(continue_=False, stopReason="Done Auditor documentation sync required", systemMessage=message)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    new_plan = subparsers.add_parser("new-plan", help="Create an initial plan template")
    new_plan.add_argument("--root")
    new_plan.add_argument("--title")
    new_plan.add_argument("--output")
    new_plan.add_argument("--locale", choices=SUPPORTED_LOCALES, default="en")
    new_plan.add_argument("--force", action="store_true")
    new_plan.set_defaults(func=cmd_new_plan)

    bootstrap = subparsers.add_parser("bootstrap", help="Create the four project documents from a plan")
    bootstrap.add_argument("--root")
    bootstrap.add_argument("--plan")
    bootstrap.add_argument("--locale", choices=SUPPORTED_LOCALES)
    bootstrap.add_argument("--force", action="store_true")
    bootstrap.set_defaults(func=cmd_bootstrap)

    install = subparsers.add_parser("install", help="Install repo guidance and lifecycle hooks")
    install.add_argument("--root")
    install.add_argument("--plan")
    install.add_argument("--locale", choices=SUPPORTED_LOCALES)
    install.set_defaults(func=cmd_install)

    audit = subparsers.add_parser("audit", help="Inspect completion and documentation state")
    audit.add_argument("--root")
    audit.add_argument("--session-id")
    audit.set_defaults(func=cmd_audit)

    mark = subparsers.add_parser("mark-synced", help="Record semantic document synchronization")
    mark.add_argument("--root")
    mark.add_argument("--session-id")
    mark.add_argument("--updated", required=True)
    mark.add_argument("--summary", required=True)
    mark.add_argument("--verification", required=True)
    mark.set_defaults(func=cmd_mark_synced)

    session_start = subparsers.add_parser("hook-session-start", help=argparse.SUPPRESS)
    session_start.add_argument("--root")
    session_start.set_defaults(func=cmd_hook_session_start)

    stop = subparsers.add_parser("hook-stop", help=argparse.SUPPRESS)
    stop.add_argument("--root")
    stop.set_defaults(func=cmd_hook_stop)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
