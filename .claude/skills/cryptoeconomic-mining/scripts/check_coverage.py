#!/usr/bin/env python3
"""Comprueba que el resultado de un lote tiene un veredicto válido por cada entrada.

Uso: check_coverage.py <lote.txt> <resultado.jsonl>
Sale con código 0 si el resultado es completo y válido, 1 en caso contrario.
"""

import json
import re
import sys
from pathlib import Path

TOPICS_FILE = Path(__file__).resolve().parent.parent / "topics.md"


def load_topics() -> set:
    text = TOPICS_FILE.read_text(encoding="utf-8")
    return set(re.findall(r"^## (\S+)\s*$", text, flags=re.MULTILINE)) | {"candidates"}


def check(batch_path: Path, result_path: Path) -> list:
    expected = [line.strip() for line in batch_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    topics = load_topics()
    errors, seen = [], set()

    for number, line in enumerate(result_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"línea {number}: no es JSON válido")
            continue
        source = record.get("source")
        if source not in expected:
            errors.append(f"línea {number}: source desconocido: {source}")
            continue
        seen.add(source)
        verdict, items = record.get("verdict"), record.get("items")
        if verdict not in ("relevant", "none") or not isinstance(items, list):
            errors.append(f"{source}: verdict o items inválidos")
            continue
        if verdict == "relevant" and not items:
            errors.append(f"{source}: relevant sin items")
        for item in items:
            if not isinstance(item, dict) or item.get("topic") not in topics:
                errors.append(f"{source}: tema desconocido: {item.get('topic') if isinstance(item, dict) else item}")
            elif not item.get("excerpt"):
                errors.append(f"{source}: item sin excerpt")

    for source in expected:
        if source not in seen:
            errors.append(f"{source}: sin veredicto")
    return errors


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    errors = check(Path(sys.argv[1]), Path(sys.argv[2]))
    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
