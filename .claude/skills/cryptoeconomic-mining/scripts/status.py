#!/usr/bin/env python3
"""Muestra el estado de la extracción: lotes totales, hechos, fallidos y pendientes.

Uso: status.py <out-dir>
"""

import subprocess
import sys
from pathlib import Path

CHECK = Path(__file__).resolve().parent / "check_coverage.py"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    state = Path(sys.argv[1]) / "_state"
    batches = sorted((state / "batches").glob("*.txt"))
    if not batches:
        print("Sin lotes")
        return 0

    done, failed, pending = [], [], []
    for batch in batches:
        batch_id = batch.stem
        result = state / "results" / f"{batch_id}.jsonl"
        if result.exists():
            ok = subprocess.run(
                [sys.executable, str(CHECK), str(batch), str(result)],
                capture_output=True,
            ).returncode == 0
            (done if ok else failed).append(batch_id)
        elif (state / "results" / f"{batch_id}.jsonl.failed").exists():
            failed.append(batch_id)
        else:
            pending.append(batch_id)

    print(f"Lotes: {len(batches)}")
    print(f"Hechos: {len(done)}")
    print(f"Fallidos: {len(failed)} {' '.join(failed)}".rstrip())
    print(f"Pendientes: {len(pending)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
