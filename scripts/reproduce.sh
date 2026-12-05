#!/usr/bin/env bash
# RevenueScope: rerun every check and re-grade every committed live batch with ONE command.
# No credentials and no model calls. Requires uv (https://docs.astral.sh/uv/).
#
#   bash scripts/reproduce.sh
#
# Steps: locked environment -> dataset validation (reference solver == hand answer on all tasks) ->
# full test suite -> for each results/<batch>/raw/: ADR-0005 grader input -> frozen grader -> byte-compare with the
# committed scores -> analysis tables and charts -> structural equal-total analysis. Outputs: ./reproduce-output/
set -euo pipefail
cd "$(dirname "$0")/.."
export REVENUESCOPE_DATA_ROOT="$PWD" REVENUESCOPE_EXPORT_ROOT="$PWD"
OUT="${OUT:-$PWD/reproduce-output}"
rm -rf "$OUT" && mkdir -p "$OUT"
RUN="uv run --locked"

echo "== 1/5 Locked environment"
uv sync --locked --quiet

echo "== 2/5 Dataset validation (every world; solver must equal the hand-written key)"
$RUN python -m revenuescope.data.validate > "$OUT/validate.txt"
echo "   $(grep -c '^OK' "$OUT/validate.txt") environments OK"

echo "== 3/5 Test suite (data + grader + runner + integration)"
$RUN python -m pytest -q 2>&1 | tail -1

echo "== 4/5 Re-grade committed live batches with the frozen grader"
shopt -s nullglob
for manifest in results/*/raw/manifest.json; do
  batch_dir="$(dirname "$(dirname "$manifest")")"; batch="$(basename "$batch_dir")"; out="$OUT/$batch"
  mkdir -p "$out"
  $RUN python -m revenuescope.runner.adr0005_grader_input --raw "$batch_dir/raw/raw.jsonl" \
       --manifest "$manifest" --output "$out/adapted" > /dev/null
  env_args=()
  for env in $($RUN python -c "import json,sys; print(' '.join(sorted({json.loads(l)['environment_id'] for l in open(sys.argv[1])})))" "$batch_dir/raw/raw.jsonl"); do
    split="${env%%_*}"; env_args+=(--environment "data/$split/$env")
  done
  $RUN python -m revenuescope.grading --runs "$out/adapted/grader-input.jsonl" "${env_args[@]}" --output "$out/scores.jsonl" > /dev/null
  if cmp -s "$out/scores.jsonl" "$batch_dir/scores.jsonl"; then match="byte-identical to committed scores"; else match="DIFFERS from committed scores"; fi
  $RUN --with matplotlib python -m revenuescope.analysis --scores "$out/scores.jsonl" --manifest "$manifest" \
       --output-dir "$out/report" --label "$batch" --plots > /dev/null
  $RUN python -m revenuescope.data.report_table "$out/report/environment-metrics.csv" \
       --metrics exact_scope,numerical_correct,normalized_scope_error > "$out/report_table.md"
  echo "   $batch: $(wc -l < "$out/scores.jsonl" | tr -d ' ') runs graded, $match"
  grep '^|' "$out/report_table.md" | sed 's/^/     /'
done

echo "== 5/5 Structural analysis (no model): wrong record sets with exactly the correct total"
$RUN python -m revenuescope.data.equal_dollar | grep "tasks have" | sed "s/^/   /"
echo "Done. Outputs in $OUT"
