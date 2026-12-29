# Reproducing VeriEnv: where it breaks and what this branch fixes

Branch `claude/verienv-repro-hindi-probe` on `kpatherya/VeriEnv` (fork of `kyle8581/VeriEnv`), Dec 28, 2026.

## Summary

The biggest blocker is in the evaluator, not the agent. On three of the five shipped
websites (coursera.org, discogs, weather), every task's check uses an operator name that
the judge does not implement (`eq`, `includes`, `geq`, `contains`, `check_include`). The
judge returns `Check failed: Unsupported operation: eq` and scores 0, so **no agent can
score above 0 on 1,500 of the 2,500 tasks**, however good it is.

This was found with an oracle check that needs no servers, browser or model: feed each
task's own stored gold answer (`tool call result`) to the judge. If the gold answer fails,
every agent answer fails too.

| Site | Tasks | Gold answer passes judge (before) | After this branch | Remaining failures |
|---|---|---|---|---|
| apartments | 500 | 480 | 480 | 20 hard "send a contact request" tasks (#464-483): gold is the new request id, check expects the listing id |
| coursera.org | 500 | **0** | 480 | 10 yes/no tasks: gold is `{"same_level": false, ...}`, check expects "No" (an agent answering "No" passes); 10 description tasks: check needs the whole description word for word, gold stores only its start |
| discogs | 500 | **0** | 495 | 3 `geq 0` tasks whose gold is a note, not a number; 1 rating stored as `100.0` vs check `100`; 1 cart task whose gold is `{"final_cart_empty": true}` vs check `0` |
| linkedin | 500 | 500 | 500 | none |
| weather | 500 | **0** | 485 | 15 login tasks (#396-410): gold is a token object, check expects the email |

Reproduce the table: `python3 -I tools/oracle_judge_check.py`

The remaining failures are mostly oracle-format artifacts (the gold is a structured object
while a natural agent answer would pass), except the apartments and weather items, where
the check does not match what the task asks for.

## Gaps found, in order of impact

1. **Unsupported judge operators (fixed).** `judge_dsl.py` implements `exact_match`,
   `must_include`, `fuzzy_match`, `must_include_all`. The task files for coursera.org
   (`eq` ×500), discogs (`eq` ×480, `includes` ×42, `geq` ×3) and weather
   (`check_include` ×460, `contains` ×40) use other names. Fix: aliases
   `eq→exact_match`, `contains/includes/check_include→must_include`, and numeric
   `geq/leq/gt/lt` that compare the first number in the answer.
2. **Weather depends on live weather (not fixed, needs a decision).** The weather
   backend calls the live Open-Meteo API (`backend/app/services/open_meteo.py`).
   259 of 500 weather tasks ask for current, hourly or daily values, and their gold
   answers were recorded around 2026-04-21 (for example "current temperature in San
   Francisco: 11.5 °C"). They cannot match on any later day. Even with the operator fix
   and a perfect agent, the reproducible ceiling on weather is about 241 of 500. Options:
   freeze a forecast snapshot in the repo and serve it offline, or regenerate gold at
   evaluation time through the SDK (rprog) instead of storing it.
3. **`check_logic` ignored (fixed).** `parse_judge_spec` reads `check_logic` ("AND"/"OR")
   but `VeriEnvTask._eval_rinfo` never passed it on, so OR tasks were judged as AND.
   No shipped task uses OR today, but generated tasks can.
4. **`eq` is strict (decision for the authors).** After the fix, `eq` behaves as
   `exact_match`, so on coursera.org and discogs the agent must answer with the bare
   value. "There are 60 courses" fails where "60" passes. The goal text does not tell the
   agent to answer with the bare value. Either add that line to the goal, or treat `eq`
   as `must_include` with word boundaries. This branch keeps the strict meaning and
   flags it.
5. **Weak or mismatched checks (not fixed).** apartments #464-483 check that the answer
   contains the listing id (for example "3"), which almost any answer containing a "3"
   passes. weather #396-410 expect an email in the answer of a login task. apartments
   #150-style yes/no tasks store the gold as `False`, so "No, it has no special offers"
   fails.
6. **Native numerals fail (fixed).** A correct answer "१५" or "১৫" failed a check
   expecting "15". The judge now maps any Unicode decimal digit to ASCII before
   comparing. ASCII answers are unaffected (oracle numbers above are identical with and
   without this change).

Earlier fixes already on this fork's `main` (by Kausar, Dec 18-21): setup script root
path (`tools/setup_verienv_agentlab_venv.sh` looked in `tools/` instead of the repo
root); task-name regex that broke on `coursera.org` (`\w+` does not match the dot);
OpenRouter pricing parse crash on `null` prices; `--max-tasks`; logging of empty model
replies; `qwen/qwen3.7-plus` config; reinstalling the local BrowserGym experiments
package with `pip install --no-deps -e ./BrowserGym/browsergym/experiments` when Python
picks up an installed copy without VeriEnv.

## What was and was not run

Verified here (no network, no installs, no model calls):
- Oracle judge check over all 2,500 tasks, before and after the fix.
- `python3 -I -m unittest discover -s BrowserGym/browsergym/experiments/tests/verienv`
  (12 tests: aliases, numeric ops, native digits, OR logic).

Not yet run: website servers, the SDK replay of gold answers against a freshly seeded
database, and any browser agent episode. Those need the project's Python and npm
dependencies plus Playwright Chromium, and agent runs need an OpenRouter key.

## Commands to run a few tasks end to end

Python 3.11 or 3.12 (not 3.13).

```bash
export CLONE_CODING_ROOT="$PWD"
PYTHON_BIN=python3.12 bash tools/setup_verienv_agentlab_venv.sh
source .venv-verienv/bin/activate
python -m pip install --no-deps -e ./BrowserGym/browsergym/experiments
playwright install chromium

# Start one site (backend seeds a deterministic DB, frontend via npm)
(cd websites/coursera.org && bash start_servers.sh)

# 5 English tasks
bash run_verienv.sh --site coursera.org --model openrouter/qwen/qwen3.7-plus --max-tasks 5
```

Each episode is capped at 30 steps, so 5 tasks is at most about 150 model calls. Where a
task scores 0, open its `report.json`: the last step's `task_info.details.failure_reason`
names the failed check. `Unsupported operation` there means the evaluator, not the agent, failed.

## Note for multilingual use

The digit fix is the only multilingual change here. In a 10-answer check, correct answers
written with Hindi values (कॉन्डो for "condo", चौबीस for "24", a name written in
Devanagari) still scored 0 of 10. Matching those needs per-language rules or answer
aliases, which belong with the multilingual benchmark rather than this fix.
