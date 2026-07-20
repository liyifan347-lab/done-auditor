from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "done_auditor.py"


def run_cli(*args: str, stdin: dict[str, object] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=json.dumps(stdin) if stdin is not None else None,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


class DoneAuditorTests(unittest.TestCase):
    def test_chinese_plan_and_document_bootstrap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            created = run_cli(
                "new-plan",
                "--root",
                str(root),
                "--title",
                "示例项目",
                "--locale",
                "zh-CN",
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            self.assertIn("# 示例项目 - 初始计划", (root / "PLAN.md").read_text(encoding="utf-8"))

            bootstrapped = run_cli(
                "bootstrap",
                "--root",
                str(root),
                "--plan",
                "PLAN.md",
                "--locale",
                "zh-CN",
            )
            self.assertEqual(bootstrapped.returncode, 0, bootstrapped.stderr)
            self.assertIn("# 示例项目 - 项目状态", (root / "PROJECT_STATUS.md").read_text(encoding="utf-8"))
            config = json.loads((root / ".done-auditor" / "config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["locale"], "zh-CN")

    def test_install_preserves_documents_and_unrelated_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PLAN.md").write_text("# Stable Project - Initial Plan\n\n## Scope\n\n- Ship it.\n", encoding="utf-8")
            (root / "ARCHITECTURE.md").write_text("# Custom Architecture\n", encoding="utf-8")
            hooks_path = root / ".codex" / "hooks.json"
            hooks_path.parent.mkdir(parents=True)
            hooks_path.write_text(
                json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "keep-me"}]}]}}),
                encoding="utf-8",
            )

            first = run_cli("install", "--root", str(root), "--plan", "PLAN.md")
            second = run_cli("install", "--root", str(root), "--plan", "PLAN.md")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual((root / "ARCHITECTURE.md").read_text(encoding="utf-8"), "# Custom Architecture\n")

            hooks = json.loads(hooks_path.read_text(encoding="utf-8"))["hooks"]
            serialized = json.dumps(hooks)
            self.assertIn("keep-me", serialized)
            self.assertEqual(serialized.count("done_auditor_hook.py hook-session-start"), 1)
            self.assertEqual(serialized.count("done_auditor_hook.py hook-stop"), 1)
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(agents.count("<!-- done-auditor:start -->"), 1)

    def test_stop_blocks_until_changed_status_is_marked_synced(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PLAN.md").write_text("# Lifecycle Project - Initial Plan\n\n## Scope\n\n- Verify lifecycle.\n", encoding="utf-8")
            installed = run_cli("install", "--root", str(root), "--plan", "PLAN.md")
            self.assertEqual(installed.returncode, 0, installed.stderr)

            payload = {"session_id": "test-session", "cwd": str(root)}
            started = run_cli("hook-session-start", "--root", str(root), stdin=payload)
            self.assertEqual(started.returncode, 0, started.stderr)
            (root / "feature.py").write_text("VALUE = 1\n", encoding="utf-8")

            blocked = run_cli("hook-stop", "--root", str(root), stdin=payload)
            self.assertEqual(blocked.returncode, 0, blocked.stderr)
            self.assertFalse(json.loads(blocked.stdout)["continue"])

            with (root / "PROJECT_STATUS.md").open("a", encoding="utf-8") as handle:
                handle.write("\n- Verified lifecycle behavior.\n")
            marked = run_cli(
                "mark-synced",
                "--root",
                str(root),
                "--session-id",
                "test-session",
                "--updated",
                "PROJECT_STATUS.md",
                "--summary",
                "Verified lifecycle",
                "--verification",
                "unittest",
            )
            self.assertEqual(marked.returncode, 0, marked.stderr)

            allowed = run_cli("hook-stop", "--root", str(root), stdin=payload)
            self.assertEqual(allowed.returncode, 0, allowed.stderr)
            self.assertTrue(json.loads(allowed.stdout)["continue"])


if __name__ == "__main__":
    unittest.main()
