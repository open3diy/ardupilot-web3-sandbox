#!/usr/bin/env python3
"""Vuelca los resultados de todos los lotes en un fichero Markdown por tema.

Uso: consolidate.py <out-dir>
Regenera <out-dir>/<tema>.md desde <out-dir>/_state/results/*.jsonl, de modo
que se puede ejecutar tantas veces como haga falta.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

URL_PATTERN = re.compile(r"^url:\s*(\S+)\s*$", re.MULTILINE)


def source_url(source: str) -> str:
    """Devuelve la URL del frontmatter si el fichero la tiene (hilos del foro)."""
    path = Path(re.sub(r":\d+-\d+$", "", source))
    try:
        head = path.read_text(encoding="utf-8", errors="replace")[:2000]
    except OSError:
        return ""
    if not head.startswith("---"):
        return ""
    match = URL_PATTERN.search(head)
    return match.group(1) if match else ""


def quote(text: str) -> str:
    lines = text.strip().splitlines() or [""]
    return "\n".join(f"> {line}".rstrip() for line in lines)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    out_dir = Path(sys.argv[1])
    results = sorted((out_dir / "_state" / "results").glob("*.jsonl"))
    by_topic = defaultdict(lambda: defaultdict(list))

    for result in results:
        for line in result.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            for item in record.get("items", []):
                entry = (item.get("excerpt", ""), item.get("note", ""))
                bucket = by_topic[item["topic"]][record["source"]]
                if entry not in bucket:
                    bucket.append(entry)

    for topic, sources in sorted(by_topic.items()):
        name = "_candidates" if topic == "candidates" else topic
        parts = [f"# {name}", "", "Extractos recopilados por la skill cryptoeconomic-mining.", ""]
        for source in sorted(sources):
            parts += [f"## {source}", ""]
            url = source_url(source)
            if url:
                parts += [f"Fuente: <{url}>", ""]
            for excerpt, note in sources[source]:
                parts += [quote(excerpt), ""]
                if note:
                    parts += [f"Nota: {note.strip()}", ""]
        (out_dir / f"{name}.md").write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
        print(f"{name}.md: {len(sources)} fuentes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
