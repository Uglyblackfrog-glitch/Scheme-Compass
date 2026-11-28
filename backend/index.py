"""Persist multilingual scheme excerpts and embeddings in SQLite."""

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

import sqlite_vec
from fastembed import TextEmbedding

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DIM = 384
WINDOW = 100
OVERLAP = 18
INDEX_VERSION = 1
FIELDS = ("summary", "benefit", "criteria", "apply")


def windows(text):
    words = text.split()
    for start in range(0, len(words), WINDOW - OVERLAP):
        end = start + WINDOW
        yield " ".join(words[start:end])
        if end >= len(words):
            break


def connect(path):
    db = sqlite3.connect(path)
    try:
        db.row_factory = sqlite3.Row
        db.enable_load_extension(True)
        sqlite_vec.load(db)
        db.enable_load_extension(False)
        return db
    except Exception:
        db.close()
        raise


class Index:
    def __init__(self, records, runtime):
        self.path = runtime / "maharashtra.sqlite3"
        runtime.mkdir(parents=True, exist_ok=True)
        cache = runtime / "embeddings"
        marker = cache / "maharashtra-minilm.ready"
        self.model = TextEmbedding(MODEL, cache_dir=str(cache), threads=4,
                                   local_files_only=marker.is_file())
        marker.touch()
        key = json.dumps([INDEX_VERSION, MODEL, WINDOW, OVERLAP, records], ensure_ascii=False, sort_keys=True)
        signature = hashlib.sha256(key.encode()).hexdigest()
        if not self.is_current(signature):
            self.build(records, signature)

    def is_current(self, signature):
        if not self.path.exists():
            return False
        try:
            with closing(connect(self.path)) as db:
                return db.execute("SELECT signature FROM index_info").fetchone()[0] == signature
        except (sqlite3.Error, TypeError):
            return False

    def build(self, records, signature):
        passages = [
            (record["id"], language, content["name"], field, excerpt, record["source"])
            for record in records
            for language, content in record["text"].items()
            for field in FIELDS
            for value in (content[field] if isinstance(content[field], list) else [content[field]])
            for excerpt in windows(value)
        ]
        vector_text = (f"{scheme} | {excerpt}" for _, _, scheme, _, excerpt, _ in passages)
        embeddings = self.model.passage_embed(vector_text, batch_size=16)
        with NamedTemporaryFile(dir=self.path.parent, suffix=".sqlite3", delete=False) as work:
            candidate = Path(work.name)
        try:
            with closing(connect(candidate)) as db, db:
                db.executescript(f"""
                    CREATE TABLE index_info (signature TEXT NOT NULL);
                    CREATE TABLE chunks (
                        id INTEGER PRIMARY KEY, scheme_id TEXT, language TEXT,
                        scheme TEXT, heading TEXT, text TEXT, source TEXT
                    );
                    CREATE VIRTUAL TABLE vectors USING vec0(embedding float[{DIM}] distance_metric=cosine);
                """)
                db.execute("INSERT INTO index_info VALUES (?)", (signature,))
                for row, vector in zip(passages, embeddings, strict=True):
                    cursor = db.execute("INSERT INTO chunks(scheme_id,language,scheme,heading,text,source) VALUES(?,?,?,?,?,?)", row)
                    db.execute("INSERT INTO vectors(rowid,embedding) VALUES(?,?)",
                               (cursor.lastrowid, sqlite_vec.serialize_float32(vector)))
            candidate.replace(self.path)
        finally:
            candidate.unlink(missing_ok=True)

    def stats(self):
        with closing(connect(self.path)) as db:
            return dict(db.execute("""SELECT (SELECT count(*) FROM chunks) AS chunks,
                       (SELECT count(*) FROM vectors) AS vectors""").fetchone())

    def search(self, question, language, scheme_id=None, limit=5):
        vector = sqlite_vec.serialize_float32(next(self.model.query_embed(question)))
        with closing(connect(self.path)) as db:
            count = db.execute("SELECT count(*) FROM chunks").fetchone()[0]
            rows = db.execute("""
                WITH ranked AS (
                    SELECT rowid, distance FROM vectors
                    WHERE embedding MATCH ? AND k=? ORDER BY distance
                )
                SELECT chunks.*, ranked.distance FROM ranked JOIN chunks ON chunks.id=ranked.rowid
                WHERE chunks.language=? AND (? IS NULL OR chunks.scheme_id=?)
                ORDER BY ranked.distance, chunks.id LIMIT ?
            """, (vector, count, language, scheme_id, scheme_id, limit)).fetchall()
        return [{**dict(row), "similarity": round(1 - row["distance"], 3)} for row in rows]
