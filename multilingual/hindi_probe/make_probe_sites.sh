#!/usr/bin/env bash
# Create local probe "sites" that run the Hindi tasks against the already-running
# English websites (apartments, coursera.org). Each probe site is just ports.json
# plus a task file, so the runner needs no code changes. Generated dirs are gitignored.
#
#   bash multilingual/hindi_probe/make_probe_sites.sh
#   bash run_verienv.sh --site apartments_hi --model <model> --max-tasks 6
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
HERE="${ROOT}/multilingual/hindi_probe"
for src in apartments coursera.org; do
  name="${src%%.*}_hi"
  dst="${ROOT}/websites/${name}"
  mkdir -p "${dst}"
  cp "${ROOT}/websites/${src}/ports.json" "${dst}/ports.json"
  cp "${HERE}/task_instructions.${src}.hi.json" "${dst}/task_instructions.json"
  # Point at the source site's live runtime ports if it was started with reserved ports.
  if [[ -f "${ROOT}/websites/${src}/.runtime/servers.json" ]]; then
    mkdir -p "${dst}/.runtime"
    cp "${ROOT}/websites/${src}/.runtime/servers.json" "${dst}/.runtime/servers.json"
  fi
  echo "Created websites/${name} (uses the running ${src} servers)"
done
