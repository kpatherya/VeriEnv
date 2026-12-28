# Hindi probe (10 VeriEnv tasks)

A small first look at what changes when VeriEnv tasks are asked in Hindi. It is a
probe, not a benchmark: 10 tasks, translated with machine assistance (Claude) and
**not yet reviewed by a native speaker**. Please treat every Hindi string here as a
draft until someone fluent has checked it.

## What is here

- `task_instructions.apartments.hi.json` (6 tasks) and
  `task_instructions.coursera.org.hi.json` (4 tasks): the original task objects with
  the instruction replaced by Hindi. Each keeps the English instruction under
  `source.instruction_en` and is marked `translation.native_speaker_reviewed: false`.
  Listing names and course titles stay in Latin script, because the agent has to find
  them on an English interface. City names are written in Devanagari (बोस्टन, कोलंबस),
  so the agent has to map them to "Boston" and "Columbus" before it can search.
- `answer_forms.hi.json`: for each task, one correct answer written five ways.
- `score_answer_forms.py`: scores those answers with the judge. No servers or models.
- `make_probe_sites.sh`: creates `websites/apartments_hi` and `websites/coursera_hi`
  locally so `run_verienv.sh` can run the Hindi tasks against the running English sites.

Source tasks: apartments #40, #90, #150, #210, #260, #400 and coursera.org #0, #30,
#250, #450 (names, a property type, a yes/no, counts, a language and a level).

## Result 1: can a correct Hindi answer pass the judge?

Every answer below is correct. The question is whether the judge accepts it.

| Answer form | Example (apartments #260, gold "24") | Original judge | This branch |
|---|---|---|---|
| English, bare value | `24` | 6/10 | 10/10 |
| English sentence | `There are 24 such townhome listings.` | 5/10 | 5/10 |
| Hindi sentence, Latin values | `ऐसी 24 टाउनहोम लिस्टिंग हैं।` | 6/10 | 6/10 |
| Hindi sentence, Devanagari digits | `ऐसी २४ टाउनहोम लिस्टिंग हैं।` | 5/10 | 6/10 |
| Hindi sentence, values in Hindi | `ऐसी चौबीस टाउनहोम लिस्टिंग हैं।` | 0/10 | 0/10 |

Run it: `python3 -I multilingual/hindi_probe/score_answer_forms.py`
(add `--judge <path>` to score another copy of `judge_dsl.py`).

What this shows:
1. Before the fix, the 4 coursera tasks fail in every form because of the unsupported
   `eq` operator (see `REPRODUCIBILITY.md`).
2. After the fix, native digits pass. Values written in Hindi never pass: कॉन्डो for
   "condo", फ़्रेंच for "French", मध्यम for "Intermediate", नहीं for `False`, a listing
   name transliterated into Devanagari, or a number written as a word. A Hindi-speaking
   agent that answers naturally in Hindi scores 0 even when it is right.
3. Sentences fail strict `eq` checks in English as well as Hindi.

So a multilingual VeriEnv needs a decision on answers, before any agent numbers mean
much: either tell the agent to give values exactly as the site shows them, or store
per-language gold aliases (and a transliteration-aware match for names). This is the
evaluation side of the problem; the agent side is Result 2.

## Result 2: agent runs (not run yet)

No agent episodes have been run for this probe. They need the site servers, Playwright
and a model key. The plan is to run the same 10 tasks in English and in Hindi with the
same model and compare, reading each failure as one of: could not map a Hindi entity to
the English UI (बोस्टन → Boston), wrong navigation, right value but answered in Hindi
(Result 1), or answered in a sentence where `eq` needs the bare value.

```bash
bash multilingual/hindi_probe/make_probe_sites.sh
bash run_verienv.sh --site apartments --model openrouter/qwen/qwen3.7-plus --max-tasks 6   # English control*
bash run_verienv.sh --site apartments_hi --model openrouter/qwen/qwen3.7-plus --max-tasks 6
```

\* `--max-tasks` takes the first N tasks, so the English control should be run on the
same task ids (#40, #90, #150, #210, #260, #400); a `--task-ids` option would make this
direct.

## How this relates to SevaBench

SevaBench (Usneek Singh) builds Hindi/Hinglish tasks in India-native domains from the
start. This probe asks a different question: what happens to an existing English
benchmark and its automatic judge when only the user's language changes. The two fit
together. The answer-matching rules found here (native digits, Hindi values,
transliterated names) apply to any Hindi benchmark graded on text answers, and
SevaBench's database-state grading avoids part of the problem by design.
