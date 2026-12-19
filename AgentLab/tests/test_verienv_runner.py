import importlib.util
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "run_verienv", ROOT / "AgentLab" / "experiments" / "run_verienv.py"
)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class VeriEnvRunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.site = self.root / "websites" / "example.org"
        self.site.mkdir(parents=True)
        (self.site / "task_instructions.json").write_text(
            json.dumps([
                {"instruction": "first"},
                {"instruction": "invalid", "is_valid": False},
                {"instruction": "second"},
            ]),
            encoding="utf-8",
        )
        (self.site / "ports.json").write_text(
            json.dumps({"ports": {"FRONTEND_PORT": 12000, "BACKEND_PORT": 12001}}),
            encoding="utf-8",
        )

    def test_0_browser_study_without_model_request(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            if not Path(playwright.chromium.executable_path).exists():
                self.skipTest("Playwright Chromium is not installed")

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"<html><body>Test website</body></html>")

            def log_message(self, format, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        port = server.server_port
        (self.site / "ports.json").write_text(
            json.dumps({"ports": {"FRONTEND_PORT": port, "BACKEND_PORT": port}}),
            encoding="utf-8",
        )
        (self.site / "task_instructions.json").write_text(json.dumps([{
            "instruction": "Answer hello",
            "judge_for_webagent": {
                "eval_type": "rinfo",
                "checks": [{"op": "exact_match", "expected": "hello"}],
            },
        }]), encoding="utf-8")

        args = runner.parse_args([
            "--site", "example.org", "--model", "openrouter/qwen/qwen3-8b",
            "--max-tasks", "1",
        ])
        with patch.dict(os.environ, {
            "CLONE_CODING_ROOT": str(self.root),
            "AGENTLAB_EXP_ROOT": str(self.root / "results"),
            "OPENROUTER_API_KEY": "test-key",
        }):
            from agentlab.agents.generic_agent.generic_agent import GenericAgent
            from agentlab.experiments.study import Study
            from agentlab.llm import tracking
            from browsergym.experiments.agent import AgentInfo

            with patch.object(
                GenericAgent, "get_action",
                return_value=('send_msg_to_user("hello")', AgentInfo()),
            ), patch.object(
                tracking, "get_pricing_openrouter",
                return_value={"qwen/qwen3-8b": {"prompt": 0.0, "completion": 0.0}},
            ), patch.object(Study, "set_reproducibility_info"):
                runner.run(args, self.root)
        summaries = list((self.root / "results").glob("**/summary_info.json"))
        self.assertEqual(len(summaries), 1)
        summary = json.loads(summaries[0].read_text())
        self.assertEqual(summary["cum_reward"], 1)

    def test_builds_study_with_task_limits_and_options(self):
        from agentlab.experiments.study import Study

        args = runner.parse_args([
            "--site", "example.org", "--model", "openrouter/qwen/qwen3.7-plus",
            "--n-repeats", "2", "--max-tasks", "1", "--max-steps", "4",
            "--no-headless", "--wait-after-action", "1.5",
        ])
        studies = []
        (self.root / ".keys").write_text("OPENROUTER_API_KEY=test-key\n", encoding="utf-8")

        def capture(study, **kwargs):
            studies.append((study, kwargs))

        with patch.dict(os.environ), \
             patch.object(runner, "check_servers") as check_servers, \
             patch.object(Study, "run", capture), \
             patch.object(Study, "find_incomplete", return_value=(0, 0)):
            os.environ.pop("OPENROUTER_API_KEY", None)
            runner.run(args, self.root)
            self.assertEqual(os.environ["OPENROUTER_API_KEY"], "test-key")

        study, kwargs = studies[0]
        self.assertEqual(study.agent_args[0].chat_model_args.model_name, "qwen/qwen3.7-plus")
        self.assertEqual(len(study.exp_args_list), 2)
        self.assertTrue(all(exp.env_args.task_name == "verienv.example.org.0" for exp in study.exp_args_list))
        self.assertTrue(all(exp.env_args.max_steps == 4 for exp in study.exp_args_list))
        self.assertTrue(all(not exp.env_args.headless for exp in study.exp_args_list))
        self.assertTrue(all(exp.env_args.pre_observation_delay == 1.5 for exp in study.exp_args_list))
        self.assertEqual(kwargs["parallel_backend"], "sequential")
        check_servers.assert_called_once_with(
            "example.org", ["http://127.0.0.1:12000", "http://127.0.0.1:12001"]
        )

    def test_rejects_empty_tasks_and_invalid_site(self):
        (self.site / "task_instructions.json").write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "No valid tasks"):
            runner.validate_site(self.root, "example.org")
        with self.assertRaisesRegex(ValueError, "Invalid website"):
            runner.validate_site(self.root, "../example.org")

    def test_missing_server_is_reported(self):
        with patch.object(runner.socket, "create_connection", side_effect=ConnectionRefusedError):
            with self.assertRaisesRegex(RuntimeError, "Start it separately"):
                runner.check_servers("example.org", ["http://127.0.0.1:12000"])

    def test_keys_loads_assignments_without_executing_shell_commands(self):
        (self.root / ".keys").write_text(
            "export OPENROUTER_API_KEY=test-key\nexit 1\n", encoding="utf-8"
        )
        output = io.StringIO()
        with patch.dict(os.environ), contextlib.redirect_stderr(output):
            os.environ.pop("OPENROUTER_API_KEY", None)
            runner.load_keys(self.root)
            self.assertEqual(os.environ["OPENROUTER_API_KEY"], "test-key")
        self.assertIn("non-assignment lines in .keys: 2", output.getvalue())

    def test_openrouter_pricing_handles_structured_fields(self):
        from agentlab.llm import tracking

        payload = {"data": [{"id": "test/model", "pricing": {
            "prompt": "0.001", "completion": "0.002", "tiers": [{"price": "0.1"}],
        }}]}
        tracking.get_pricing_openrouter.cache_clear()
        self.addCleanup(tracking.get_pricing_openrouter.cache_clear)
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}), \
             patch.object(tracking.requests, "get") as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = payload
            self.assertEqual(tracking.get_pricing_openrouter()["test/model"], {
                "prompt": 0.001, "completion": 0.002,
            })

    def test_report_supports_site_names_with_dots(self):
        report_spec = importlib.util.spec_from_file_location(
            "generate_exp_report", ROOT / "tools" / "generate_exp_report.py"
        )
        report = importlib.util.module_from_spec(report_spec)
        report_spec.loader.exec_module(report)
        info = report.extract_task_info("verienv.example.org.0", self.root)
        self.assertEqual(info["site"], "example.org")
        self.assertEqual(info["instruction"], "first")

    def test_report_cli_uses_default_clone_root(self):
        subprocess.run(
            [sys.executable, str(ROOT / "tools" / "generate_exp_report.py"), str(self.root)],
            check=True,
            capture_output=True,
            text=True,
        )
        summary = json.loads((self.root / "study_summary.json").read_text())
        self.assertEqual(summary["total_experiments"], 0)

if __name__ == "__main__":
    unittest.main()
