#!/usr/bin/env python3
"""Run an AgentLab study against an already-running VeriEnv website."""

import argparse
import io
import json
import os
import re
import socket
import sys
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[2]


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def nonnegative_float(value):
    number = float(value)
    if not 0 <= number < float("inf"):
        raise argparse.ArgumentTypeError("must be a finite non-negative number")
    return number


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True, help="Name of the website directory")
    parser.add_argument("--model", default="vllm/qwen3-4b")
    parser.add_argument("--jobs", type=positive_int, default=1)
    parser.add_argument("--n-repeats", type=positive_int, default=1)
    parser.add_argument("--max-steps", type=positive_int, default=30)
    parser.add_argument("--max-tasks", type=positive_int)
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--no-stop", action="store_true", help="Compatibility option; servers are managed separately")
    parser.add_argument("--no-think", action="store_true")
    parser.add_argument("--som", action="store_true", help="Use set-of-marks screenshots")
    parser.add_argument("--wait-after-action", type=nonnegative_float)
    return parser.parse_args(argv)


def validate_site(root, site):
    if not site or site in {".", ".."} or Path(site).name != site:
        raise ValueError(f"Invalid website name: {site!r}")
    task_file = root / "websites" / site / "task_instructions.json"
    try:
        data = json.loads(task_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot load tasks from {task_file}: {exc}") from exc
    tasks = data if isinstance(data, list) else data.get("tasks") if isinstance(data, dict) else None
    if not isinstance(tasks, list):
        raise ValueError(f"Expected a list of tasks in {task_file}")
    if not any(isinstance(task, dict) and task.get("is_valid") is not False for task in tasks):
        raise ValueError(f"No valid tasks found in {task_file}")


def check_servers(site, urls):
    for url in dict.fromkeys(urls):
        parsed = urlparse(url)
        try:
            with socket.create_connection((parsed.hostname, parsed.port), timeout=2):
                pass
        except OSError as exc:
            raise RuntimeError(
                f"Website server is not reachable at {url}. "
                f"Start it separately (for example: cd websites/{site} && bash start_servers.sh)."
            ) from exc


def load_keys(root):
    from dotenv import load_dotenv

    path = root / ".keys"
    if not path.exists():
        return
    assignments = []
    ignored = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if re.match(r"^\s*(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=", line):
            assignments.append(line)
        else:
            ignored.append(str(number))
    if ignored:
        print(f"Ignoring non-assignment lines in .keys: {', '.join(ignored)}", file=sys.stderr)
    load_dotenv(stream=io.StringIO("\n".join(assignments)), override=False)


def run(args, root=ROOT):
    validate_site(root, args.site)
    os.environ["CLONE_CODING_ROOT"] = str(root)

    load_keys(root)

    try:
        from browsergym.experiments.verienv.task import _ports_for_site
    except ModuleNotFoundError as exc:
        if exc.name in {"browsergym.experiments.verienv", "browsergym.experiments.verienv.task"}:
            raise RuntimeError(
                "The local BrowserGym VeriEnv integration is not installed. "
                "Run: bash tools/setup_verienv_agentlab_venv.sh"
            ) from exc
        raise

    from browsergym.experiments.benchmark.configs import _make_verienv_site_benchmark
    from agentlab.agents.generic_agent import AGENT_CUSTOM
    from agentlab.experiments.study import Study
    from agentlab.llm.chat_api import OpenRouterModelArgs, SelfHostedModelArgs
    from agentlab.llm.llm_configs import CHAT_MODEL_ARGS_DICT

    if args.model not in CHAT_MODEL_ARGS_DICT:
        raise ValueError(f"Unknown model {args.model!r}; use bash run_verienv.sh --list-models")
    model = deepcopy(CHAT_MODEL_ARGS_DICT[args.model])
    if isinstance(model, OpenRouterModelArgs) and not os.getenv("OPENROUTER_API_KEY"):
        raise ValueError("OPENROUTER_API_KEY is required for OpenRouter models")
    if args.no_think:
        if not isinstance(model, SelfHostedModelArgs) or model.backend != "vllm":
            raise ValueError("--no-think requires a vLLM model")
        model.no_think = True
    if args.som and not model.vision_support:
        raise ValueError("--som requires a model with vision support")

    benchmark = _make_verienv_site_benchmark(args.site, n_repeats=args.n_repeats)
    if args.max_tasks is not None:
        selected = list(dict.fromkeys(env.task_name for env in benchmark.env_args_list))[:args.max_tasks]
        benchmark.env_args_list = [
            env for env in benchmark.env_args_list if env.task_name in selected
        ]
    for env in benchmark.env_args_list:
        env.max_steps = args.max_steps
        env.headless = args.headless

    agent = deepcopy(AGENT_CUSTOM)
    agent.chat_model_args = model
    agent.__post_init__()
    if args.som:
        agent.flags.obs.use_screenshot = True
        agent.flags.obs.use_som = True

    ports = _ports_for_site(root, args.site)
    check_servers(args.site, [ports.frontend_url, ports.backend_url])
    study = Study([agent], benchmark)
    if args.wait_after_action is not None:
        for exp in study.exp_args_list:
            exp.env_args.pre_observation_delay = args.wait_after_action
    print(f"Running {len(study.exp_args_list)} experiments; website servers are managed separately.", flush=True)
    run_options = {
        "n_jobs": args.jobs,
        "parallel_backend": "sequential" if args.jobs == 1 else "ray",
        "n_relaunch": 1,
    }
    if "AGENTLAB_EXP_ROOT" in os.environ:
        run_options["exp_root"] = Path(os.environ["AGENTLAB_EXP_ROOT"])
    study.run(**run_options)
    incomplete, errors = study.find_incomplete(include_errors=True)
    if incomplete:
        raise RuntimeError(
            f"Study has {incomplete} incomplete or errored experiments ({errors} errors); "
            f"see {study.dir} for details."
        )
    print(f"Study saved to {study.dir}")


def main(argv=None):
    args = parse_args(argv)
    try:
        run(args)
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
