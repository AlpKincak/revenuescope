#!/usr/bin/env bash
# RevenueScope: rerun every check and re-grade every stored model output with ONE command.
#
#   bash scripts/reproduce.sh
#
# This is DETERMINISTIC REPRODUCTION OF STORED RESULTS. It makes no model calls and needs no credentials; every
# number it prints is recomputed from files committed in this repository and must match byte for byte.
# It does NOT re-run models. Fresh inference needs provider credentials and paid compute, and its outputs are not
# expected to be byte-identical to the stored ones (hosted models change, and providers are not deterministic even
# at temperature 0). See results/README.md.
#
# Steps: locked environment -> dataset validation (reference solver == hand answer on all tasks) -> full test suite
# -> Condition A evidence reachability (a dataset property, kept apart from any model result; ADR-0006)
# -> stored-artifact integrity (results/registry.json: categories, identifiers, settings, SHA-256 hashes) -> for every
# registered batch: grader input (ADR-0005; or, for matched A/B/C batches, tool-trace replay plus matched input)
# -> frozen grader -> byte-compare with the stored scores -> per-batch tables
# -> structural equal-total analysis. Requires uv (https://docs.astral.sh/uv/). Outputs: ./reproduce-output/
set -euo pipefail
cd "$(dirname "$0")/.."
export REVENUESCOPE_DATA_ROOT="$PWD" REVENUESCOPE_EXPORT_ROOT="$PWD"
OUT="${OUT:-$PWD/reproduce-output}"
rm -rf "$OUT" && mkdir -p "$OUT"
RUN="uv run --locked"
failures=0

echo "Deterministic reproduction of stored results (no model calls, no credentials)."
echo "== 1/7 Locked environment"
uv sync --locked --quiet

echo "== 2/7 Dataset validation (every world; solver must equal the hand-written key)"
$RUN python -m revenuescope.data.validate > "$OUT/validate.txt"
echo "   $(grep -c '^OK' "$OUT/validate.txt") environments OK"

echo "== 3/7 Test suite (data + grader + runner + integration)"
$RUN python -m pytest -q 2>&1 | tail -1

echo "== 4/7 Condition A evidence reachability (dataset property; deterministic, no model; ADR-0006)"
if $RUN python -m revenuescope.diagnostics.reachability --root . --output "$OUT/reachability.json" > "$OUT/reachability.txt"; then
  echo "   $(head -1 "$OUT/reachability.txt")"
else
  failures=$((failures + 1)); sed 's/^/   /' "$OUT/reachability.txt"
fi
echo "== 5/7 Stored-artifact integrity (results/registry.json)"
if $RUN python -m revenuescope.data.artifacts verify > "$OUT/artifacts.txt"; then
  echo "   $(tail -1 "$OUT/artifacts.txt")"
else
  failures=$((failures + 1)); grep '^ERROR' "$OUT/artifacts.txt" | sed 's/^/   /'; echo "   $(tail -1 "$OUT/artifacts.txt")"
fi

echo "== 6/7 Re-grade every stored batch with the frozen grader"
echo "   Only [headline] batches enter headline comparisons. [pilot] and [supplementary] are reported separately;"
echo "   [incomplete] is run status only; [diagnostic], [smoke] and [calibration] are graded for compatibility only."
while read -r batch category stored state; do
  batch_dir="results/$batch"; manifest="$batch_dir/raw/manifest.json"; out="$OUT/$batch"
  mkdir -p "$out"
  mode=$($RUN python -c "import json,sys; print(json.load(open(sys.argv[1])).get('mode',''))" "$manifest")
  if [ "$mode" = "matched-v1" ]; then
    # ADR-0006 matched A/B/C batch: replay every Condition A tool call, then prepare the grader input.
    if ! $RUN python -m revenuescope.runner.replay --raw "$batch_dir/raw/raw.jsonl" --root . --manifest "$manifest" > "$out/replay.txt"; then
      failures=$((failures + 1)); sed 's/^/     /' "$out/replay.txt"
    fi
    $RUN python -m revenuescope.runner.matched_grader_input --raw "$batch_dir/raw/raw.jsonl" \
         --manifest "$manifest" --output "$out/adapted" > /dev/null
  else
    $RUN python -m revenuescope.runner.adr0005_grader_input --raw "$batch_dir/raw/raw.jsonl" \
         --manifest "$manifest" --output "$out/adapted" > /dev/null
  fi
  env_args=()
  for env in $($RUN python -c "import json,sys; print(' '.join(sorted({json.loads(l)['environment_id'] for l in open(sys.argv[1])})))" "$batch_dir/raw/raw.jsonl"); do
    split="${env%%_*}"; env_args+=(--environment "data/$split/$env")
  done
  $RUN python -m revenuescope.grading --runs "$out/adapted/grader-input.jsonl" "${env_args[@]}" --output "$out/scores.jsonl" > /dev/null
  if [ "$stored" = "stored" ]; then
    if cmp -s "$out/scores.jsonl" "$batch_dir/scores.jsonl"; then match="byte-identical to stored scores"
    else match="DIFFERS from stored scores"; failures=$((failures + 1)); fi
  else
    match="graded; no stored scores to compare"
  fi
  [ "$state" = "redacted" ] && match="$match (published manifest redacted; see results/registry.json)"
  echo "   [$category] $batch: $(wc -l < "$out/scores.jsonl" | tr -d ' ') runs graded, $match"
  case "$category" in
    headline|pilot|supplementary)
      $RUN --with matplotlib python -m revenuescope.analysis --scores "$out/scores.jsonl" --manifest "$manifest" \
           --output-dir "$out/report" --label "$batch" --plots > /dev/null
      $RUN python -m revenuescope.data.report_table "$out/report/environment-metrics.csv" \
           --metrics exact_scope,numerical_correct,normalized_scope_error > "$out/report_table.md"
      grep '^|' "$out/report_table.md" | sed 's/^/     /' ;;
    incomplete)
      echo "     run status only: $($RUN python -m revenuescope.data.artifacts status "$batch_dir")" ;;
  esac
done < <($RUN python -m revenuescope.data.artifacts list-regrade)

echo "== 7/7 Structural analysis (no model): wrong record sets with exactly the correct total"
$RUN python -m revenuescope.data.equal_dollar | grep "tasks have" | sed "s/^/   /"
if [ "$failures" -ne 0 ]; then
  echo "FAILED: $failures check(s) did not reproduce. Outputs in $OUT"; exit 1
fi
echo "Done: every stored result reproduced. Outputs in $OUT"
