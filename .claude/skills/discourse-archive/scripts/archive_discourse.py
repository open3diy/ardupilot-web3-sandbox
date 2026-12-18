#!/usr/bin/env python3
"""Archiva los mensajes públicos de un foro Discourse usando su API JSON.

Recorre /posts.json de los mensajes más nuevos a los más antiguos, los guarda
en SQLite y genera un fichero Markdown por tema sin más peticiones.
"""

import argparse
import fcntl
import json
import re
import sqlite3
import sys
import time
import zlib
from collections.abc import Iterator
from pathlib import Path

import requests

DEFAULT_URL = "https://discuss.ardupilot.org"
DEFAULT_OUTPUT = "knowledge-base/discuss.ardupilot.org"
USER_AGENT = "discourse-archiver/1.0"
MAX_ATTEMPTS = 8
MAX_WAIT = 300
MIN_DELAY = 1.0

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY,
    topic_id INTEGER NOT NULL,
    post_number INTEGER NOT NULL,
    data BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS posts_by_topic ON posts (topic_id, post_number);
-- Tramos por descargar: ids menores que "cursor" y mayores que "floor".
CREATE TABLE IF NOT EXISTS pending (
    id INTEGER PRIMARY KEY,
    cursor INTEGER NOT NULL,
    floor INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class ArchiveError(Exception):
    """Fallo que obliga a parar; lo ya descargado queda guardado."""


class Client:
    """Cliente HTTP secuencial, con pausa entre peticiones y reintentos."""

    def __init__(self, base_url: str, delay: float) -> None:
        self.base_url = base_url.rstrip("/")
        self.delay = delay
        self.bytes_received = 0
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT

    def get_json(self, path: str, **params: int) -> dict:
        for attempt in range(MAX_ATTEMPTS):
            wait = min(5 * 2**attempt, MAX_WAIT)
            try:
                response = self.session.get(
                    f"{self.base_url}{path}", params=params, timeout=90
                )
                if response.status_code == 200:
                    data = response.json()
                    self.bytes_received += len(response.content)
                    time.sleep(self.delay)
                    return data
                reason = f"HTTP {response.status_code}"
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After", "")
                    if retry_after.isdigit():
                        wait = max(wait, int(retry_after) + 1)
                elif response.status_code < 500:
                    raise ArchiveError(f"{path}: {reason}")
            except requests.RequestException as error:
                reason = type(error).__name__
            if attempt < MAX_ATTEMPTS - 1:
                print(f"{path}: {reason}, reintento en {wait} s", flush=True)
                time.sleep(wait)
        raise ArchiveError(f"{path}: sin respuesta válida tras {MAX_ATTEMPTS} intentos")


def save_posts(db: sqlite3.Connection, posts: list[dict]) -> None:
    db.executemany(
        "INSERT OR REPLACE INTO posts VALUES (?, ?, ?, ?)",
        [
            (
                post["id"],
                post["topic_id"],
                post["post_number"],
                zlib.compress(json.dumps(post, ensure_ascii=False).encode()),
            )
            for post in posts
        ],
    )


def fetch_page(client: Client, **params: int) -> list[dict]:
    data = client.get_json("/posts.json", **params)
    if "latest_posts" not in data:
        raise ArchiveError("/posts.json: respuesta sin 'latest_posts'")
    return data["latest_posts"]


def sync(db: sqlite3.Connection, client: Client, max_pages: int | None) -> None:
    site = client.get_json("/site.json")
    stats = client.get_json("/about.json")["about"]["stats"]
    known_max = db.execute("SELECT COALESCE(MAX(id), 0) FROM posts").fetchone()[0]
    posts = fetch_page(client)
    if not posts:
        raise ArchiveError("/posts.json: la primera página está vacía")

    with db:
        db.executemany(
            "INSERT OR REPLACE INTO meta VALUES (?, ?)",
            [
                ("base_url", client.base_url),
                ("categories", json.dumps(site["categories"])),
                ("stats", json.dumps(stats)),
            ],
        )
        save_posts(db, posts)
        lowest = min(post["id"] for post in posts)
        if lowest > known_max + 1:
            db.execute(
                "INSERT INTO pending (cursor, floor) VALUES (?, ?)", (lowest, known_max)
            )

    pages = 1
    start = time.monotonic()
    while max_pages is None or pages < max_pages:
        row = db.execute(
            "SELECT id, cursor, floor FROM pending ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            break
        range_id, cursor, floor = row
        posts = fetch_page(client, before=cursor)
        pages += 1
        # Una página puede venir vacía si sus mensajes no son públicos: como
        # cubre al menos 50 ids, se retrocede esa cantidad sin perder nada.
        lowest = min((post["id"] for post in posts), default=cursor - 50)
        if lowest >= cursor:
            raise ArchiveError(f"La paginación no avanza en before={cursor}")
        with db:
            save_posts(db, posts)
            if lowest <= floor + 1:
                db.execute("DELETE FROM pending WHERE id = ?", (range_id,))
            else:
                db.execute(
                    "UPDATE pending SET cursor = ? WHERE id = ?", (lowest, range_id)
                )
        if pages % 20 == 0:
            rate = (time.monotonic() - start) / (pages - 1)
            print(
                f"{pages} páginas, {rate:.1f} s/página, "
                f"{client.bytes_received / 1e6:.0f} MB recibidos, cursor {lowest}",
                flush=True,
            )
    show_status(db)


def show_status(db: sqlite3.Connection) -> None:
    count, topics = db.execute(
        "SELECT COUNT(*), COUNT(DISTINCT topic_id) FROM posts"
    ).fetchone()
    stats = json.loads(read_meta(db, "stats") or "{}")
    print(
        f"Mensajes: {count} de {stats.get('posts_count', '?')}. "
        f"Temas: {topics} de {stats.get('topics_count', '?')}."
    )
    ranges = db.execute("SELECT cursor, floor FROM pending").fetchall()
    for cursor, floor in ranges:
        print(f"Pendiente: ids entre {floor} y {cursor}")
    if not ranges and count:
        print("Descarga completa: no hay tramos pendientes.")


def read_meta(db: sqlite3.Connection, key: str) -> str | None:
    row = db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def safe_name(value: str | None, fallback: str) -> str:
    """Convierte un texto del servidor en un nombre de fichero seguro."""
    name = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return name[:100] or fallback


def iter_topics(db: sqlite3.Connection) -> Iterator[list[dict]]:
    topic: list[dict] = []
    for (data,) in db.execute("SELECT data FROM posts ORDER BY topic_id, post_number"):
        post = json.loads(zlib.decompress(data))
        if topic and topic[0]["topic_id"] != post["topic_id"]:
            yield topic
            topic = []
        topic.append(post)
    if topic:
        yield topic


def render_topic(topic: list[dict], base_url: str, category: str) -> str:
    first = topic[0]
    title = first["topic_title"]
    lines = [
        "---",
        f"title: {json.dumps(title, ensure_ascii=False)}",
        f"url: {base_url}/t/{first['topic_id']}",
        f"category: {json.dumps(category, ensure_ascii=False)}",
        f"created_at: {first['created_at']}",
        f"posts_archived: {len(topic)}",
        "---",
        "",
        f"# {title}",
    ]
    for post in topic:
        accepted = " (solución aceptada)" if post.get("accepted_answer") else ""
        lines += [
            "",
            f"## #{post['post_number']} {post['username']}, {post['created_at']}{accepted}",
            "",
            (post.get("raw") or post.get("cooked") or "").strip(),
        ]
    return "\n".join(lines) + "\n"


def export(db: sqlite3.Connection, output: Path) -> None:
    base_url = read_meta(db, "base_url")
    if base_url is None:
        raise ArchiveError("No hay datos descargados: ejecuta antes 'sync'")
    categories = {c["id"]: c for c in json.loads(read_meta(db, "categories") or "[]")}
    topics_dir = output / "topics"
    written: set[Path] = set()
    for topic in iter_topics(db):
        first = topic[0]
        category = categories.get(first["category_id"], {})
        folder = topics_dir / safe_name(category.get("slug"), "uncategorized")
        path = folder / f"{first['topic_id']}-{safe_name(first['topic_slug'], 'topic')}.md"
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(
            render_topic(topic, base_url, category.get("name", "")), encoding="utf-8"
        )
        written.add(path)
    # Elimina versiones antiguas de temas que cambiaron de título o categoría.
    for path in topics_dir.glob("*/*.md"):
        if path not in written:
            path.unlink()
    print(f"{len(written)} temas exportados en {topics_dir}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["sync", "export", "status"])
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--output", type=Path, default=Path(DEFAULT_OUTPUT))
    parser.add_argument("--delay", type=float, default=MIN_DELAY, help="segundos entre peticiones (mínimo 1)")
    parser.add_argument("--max-pages", type=int, help="límite de páginas, para pruebas")
    args = parser.parse_args()
    if args.delay < MIN_DELAY:
        parser.error("--delay no puede ser menor que 1")
    if args.max_pages is not None and args.max_pages < 1:
        parser.error("--max-pages debe ser al menos 1")
    return args


def main() -> int:
    args = parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with open(args.output / ".lock", "w") as lock:
        try:
            if args.command != "status":
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            db = sqlite3.connect(args.output / "forum.db", timeout=30)
            db.executescript(SCHEMA)
            stored_url = read_meta(db, "base_url")
            if args.command == "sync":
                client = Client(args.url, args.delay)
                if stored_url not in (None, client.base_url):
                    raise ArchiveError(f"{args.output} ya contiene otro foro: {stored_url}")
                sync(db, client, args.max_pages)
            elif args.command == "export":
                export(db, args.output)
            else:
                show_status(db)
        except BlockingIOError:
            print("Ya hay otra ejecución en marcha sobre esta carpeta", file=sys.stderr)
            return 1
        except ArchiveError as error:
            print(f"Parado: {error}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            print("\nInterrumpido. Repite 'sync' para continuar.", file=sys.stderr)
            return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
