#!/usr/bin/env bash
# Procesa los lotes pendientes con una sesión nueva de `claude -p` por lote.
#
# Uso: run_batches.sh <out-dir> [max-lotes] [rehacer]
#   max-lotes: cuántos lotes procesar en esta ejecución (0 = todos)
#   rehacer: lotes cuyo resultado se borra antes de empezar, para volver a
#            procesarlos; rangos y números separados por comas, por ejemplo 1-5,8
# Variables opcionales:
#   MODEL (por defecto sonnet), LENS (por defecto cryptoeconomic-design.md), RETRIES (por defecto 1)
#
# Un lote está hecho cuando su resultado pasa check_coverage.py, así que la
# ejecución se puede parar y reanudar. Si un lote falla tras los reintentos,
# la ejecución se detiene.

set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:?Uso: run_batches.sh <out-dir> [max-lotes]}"
MAX="${2:-0}"
REDO="${3:-}"
MODEL="${MODEL:-sonnet}"
LENS="${LENS:-cryptoeconomic-design.md}"
RETRIES="${RETRIES:-1}"

REPO_ROOT="$(cd "$SKILL_DIR/../../.." && pwd)"
PYTHON="$REPO_ROOT/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  echo "No se encuentra el entorno virtual en $PYTHON" >&2
  exit 1
fi

STATE="$OUT/_state"
mkdir -p "$STATE/results" "$STATE/logs"
CHECK="$SKILL_DIR/scripts/check_coverage.py"

# Borra los resultados de los lotes que hay que rehacer
if [[ -n "$REDO" ]]; then
  IFS=',' read -ra parts <<< "$REDO"
  for part in "${parts[@]}"; do
    first="${part%-*}"
    last="${part#*-}"
    for (( n = 10#$first; n <= 10#$last; n++ )); do
      id="$(printf '%04d' "$n")"
      rm -f "$STATE/results/$id.jsonl" "$STATE/results/$id.jsonl.failed"
      echo "Lote $id marcado para rehacer"
    done
  done
fi

build_prompt() {
  local batch="$1"
  cat "$SKILL_DIR/prompts/extract-batch.md"
  printf '\n## Lente\n\n'
  cat "$LENS"
  printf '\n## Temas\n\n'
  cat "$SKILL_DIR/topics.md"
  printf '\n## Lote\n\n'
  cat "$batch"
}

processed=0
for batch in "$STATE"/batches/*.txt; do
  id="$(basename "$batch" .txt)"
  result="$STATE/results/$id.jsonl"

  if [[ -f "$result" ]] && "$PYTHON" "$CHECK" "$batch" "$result" 2>/dev/null; then
    continue
  fi
  if [[ "$MAX" -gt 0 && "$processed" -ge "$MAX" ]]; then
    break
  fi

  attempt=0
  until (( attempt > RETRIES )); do
    echo "Lote $id (intento $((attempt + 1)))"
    build_prompt "$batch" > "$STATE/logs/$id.prompt.md"
    claude -p --model "$MODEL" \
      --allowedTools "Read" \
      --disallowedTools "Bash" "Grep" "Glob" "Write" "Edit" "WebFetch" "WebSearch" "Agent" \
      < "$STATE/logs/$id.prompt.md" \
      > "$STATE/logs/$id.out" 2> "$STATE/logs/$id.err" || true
    grep '^{' "$STATE/logs/$id.out" > "$result" || true
    if "$PYTHON" "$CHECK" "$batch" "$result" 2> "$STATE/logs/$id.check"; then
      break
    fi
    attempt=$((attempt + 1))
  done

  if (( attempt > RETRIES )); then
    echo "El lote $id ha fallado. Revisa $STATE/logs/$id.check y $STATE/logs/$id.err" >&2
    mv "$result" "$result.failed"
    exit 1
  fi
  processed=$((processed + 1))
done

total=$(find "$STATE/batches" -name '*.txt' | wc -l)
done_count=$(find "$STATE/results" -name '*.jsonl' | wc -l)
echo "Lotes procesados en esta ejecución: $processed. Con resultado: $done_count de $total."
