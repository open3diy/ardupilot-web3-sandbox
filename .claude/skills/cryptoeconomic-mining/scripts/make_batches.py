#!/usr/bin/env python3
"""Reparte los ficheros de texto de la base de conocimiento en lotes por tokens.

Se ejecuta desde la raíz del repositorio. Recorre las carpetas en orden,
descarta lo que no es texto y los duplicados, parte los ficheros grandes por
líneas y agrupa todo en lotes de un tamaño máximo de tokens estimados.

Salida en <out>/_state/:
- batches/NNNN.txt: una entrada por línea, "ruta" o "ruta:inicio-fin"
- inventory.tsv: entrada, tokens estimados y lote
"""

import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

CHARS_PER_TOKEN = 4
SKIP_DIRS = {".git", "node_modules", "__pycache__", "_state"}
SKIP_EXTENSIONS = {
    # imágenes y multimedia
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".svg", ".webp", ".tif", ".tiff",
    ".mp4", ".mov", ".avi", ".mp3", ".wav",
    # binarios, firmware y datos de vuelo
    ".bin", ".hex", ".apj", ".elf", ".o", ".a", ".so", ".dll", ".exe", ".dat",
    ".tlog", ".log", ".ulg", ".bbl",
    # parámetros de vehículos
    ".param", ".parm",
    # documentos y comprimidos
    ".pdf", ".zip", ".gz", ".tgz", ".xz", ".7z", ".tar", ".whl",
    # fuentes
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
}


def is_text(path: Path) -> bool:
    """Considera texto un fichero UTF-8 sin bytes nulos en sus primeros 8 KB."""
    with path.open("rb") as handle:
        chunk = handle.read(8192)
    if b"\0" in chunk:
        return False
    try:
        chunk.decode("utf-8")
    except UnicodeDecodeError as error:
        # Un carácter multibyte cortado al final del bloque no invalida el fichero
        return error.start >= len(chunk) - 4
    return True


def iter_files(start: Path, out_dir: Path):
    """Recorre start en orden alfabético, saltando carpetas excluidas y la salida."""
    if start.is_file():
        yield start
        return
    for current, dirs, files in os.walk(start):
        current_path = Path(current)
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS and (current_path / d).resolve() != out_dir
        )
        for name in sorted(files):
            yield current_path / name


def split_entries(path: Path, piece_chars: int):
    """Devuelve las entradas de un fichero: entero o en trozos de líneas."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) <= piece_chars:
        return [(str(path), len(text))]
    entries = []
    start, size = 1, 0
    for number, line in enumerate(text.splitlines(keepends=True), start=1):
        if size and size + len(line) > piece_chars:
            entries.append((f"{path}:{start}-{number - 1}", size))
            start, size = number, 0
        size += len(line)
    if size:
        entries.append((f"{path}:{start}-{number}", size))
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, help="carpeta de salida de la extracción")
    parser.add_argument(
        "--include", action="append", default=None,
        help="carpeta o fichero a recorrer (repetible); por defecto knowledge-base",
    )
    parser.add_argument("--budget", type=int, default=60000, help="tokens máximos por lote")
    parser.add_argument("--piece", type=int, default=20000, help="tokens máximos por trozo de fichero")
    parser.add_argument("--force", action="store_true", help="regenera los lotes y borra los resultados")
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    state = Path(args.out) / "_state"
    batches_dir = state / "batches"
    if batches_dir.exists():
        if not args.force:
            print(f"Ya existen lotes en {batches_dir}. Usa --force para regenerarlos.", file=sys.stderr)
            return 1
        shutil.rmtree(state)
    batches_dir.mkdir(parents=True)

    budget_chars = args.budget * CHARS_PER_TOKEN
    piece_chars = args.piece * CHARS_PER_TOKEN
    seen_hashes = set()
    stats = {"text": 0, "skipped_ext": 0, "skipped_binary": 0, "duplicates": 0, "empty": 0}
    batches, current, current_chars = [], [], 0

    for include in args.include or ["knowledge-base"]:
        for path in iter_files(Path(include), out_dir):
            if path.suffix.lower() in SKIP_EXTENSIONS:
                stats["skipped_ext"] += 1
                continue
            if path.is_symlink() or not path.is_file():
                continue
            if path.stat().st_size == 0:
                stats["empty"] += 1
                continue
            if not is_text(path):
                stats["skipped_binary"] += 1
                continue
            digest = hashlib.sha1(path.read_bytes()).hexdigest()
            if digest in seen_hashes:
                stats["duplicates"] += 1
                continue
            seen_hashes.add(digest)
            stats["text"] += 1
            for entry, chars in split_entries(path, piece_chars):
                if current and current_chars + chars > budget_chars:
                    batches.append(current)
                    current, current_chars = [], 0
                current.append((entry, chars))
                current_chars += chars
    if current:
        batches.append(current)

    total_chars = 0
    with (state / "inventory.tsv").open("w", encoding="utf-8") as inventory:
        inventory.write("entry\ttokens\tbatch\n")
        for index, batch in enumerate(batches, start=1):
            batch_id = f"{index:04d}"
            lines = [entry for entry, _ in batch]
            (batches_dir / f"{batch_id}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            for entry, chars in batch:
                inventory.write(f"{entry}\t{chars // CHARS_PER_TOKEN}\t{batch_id}\n")
                total_chars += chars

    print(f"Ficheros de texto: {stats['text']}")
    print(f"Descartados por extensión: {stats['skipped_ext']}, binarios: {stats['skipped_binary']}, "
          f"vacíos: {stats['empty']}, duplicados: {stats['duplicates']}")
    print(f"Tokens estimados: {total_chars // CHARS_PER_TOKEN}")
    print(f"Lotes: {len(batches)} en {batches_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
