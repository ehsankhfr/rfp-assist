"""Keep public reference notes and private sources separate. Rank only eligible rows."""

import hashlib
import json
import math
import re
from datetime import date as calendar_date
from pathlib import Path

from .documents import Problem

PUBLIC = ("UK procurement", "Engineering")


def library(notes=None):
    if notes is None:
        notes = [p.read_text() for p in sorted(Path("knowledge").glob("*.md"))]
    if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
        raise Problem("Invalid knowledge pack.")
    for note in notes:
        header, *cards = note.split("\n## ")
        kind, date = header.strip().removeprefix("# ").split(" | ")
        if kind not in PUBLIC or not cards or not calendar_date.fromisoformat(date):
            raise Problem("Invalid library.")
        for card in cards:
            title, url, text = card.strip().split("\n", 2)
            if not url.startswith("https://") or len(text) < 80:
                raise Problem("Invalid reference note.")
            yield kind, title, f"{url} • checked {date}", text.strip()


def split(text, size=1400, overlap=150):
    start = 0
    while start < len(text):
        end = start + size
        if end < len(text):
            for sep in ("\n", ". ", " "):
                point = text.rfind(sep, start + size // 2, end)
                if point != -1:
                    end = point + 1
                    break
        yield text[start:end]
        if end >= len(text):
            break
        start = end - overlap


def vectors(call, inputs):
    result = call("embed", inputs)
    if not isinstance(result, list) or len(result) != len(inputs):
        raise Problem("EmbeddingGemma returned the wrong number of vectors.")
    for values in result:
        if not values or not all(math.isfinite(v) for v in values) or not any(values):
            raise Problem("EmbeddingGemma returned an invalid vector.")
        yield json.dumps(values)


def index(db, call, docs):
    rows = [
        (d["id"], i, d["title"] + "\n" + text)
        for d in docs
        for i, text in enumerate(split(d["body"]), 1)
    ]
    for start in range(0, len(rows), 8):
        batch = rows[start : start + 8]
        embeds = vectors(
            call, ["title: " + row[2].replace("\n", " | text: ", 1) for row in batch]
        )
        with db.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks(doc,seq,body,embedding) VALUES(%s,%s,%s,%s::vector)",
                [(*row, vec) for row, vec in zip(batch, embeds, strict=True)],
            )


def bootstrap(db, call, model_id, notes=None):
    db.execute(Path("app/schema.sql").read_text())
    cards = list(library(notes))
    if {c[0] for c in cards} != set(PUBLIC):
        raise Problem("Both public knowledge libraries are required.")
    fingerprint = hashlib.sha256(
        json.dumps([model_id, cards, "chunk-v1"]).encode()
    ).hexdigest()
    old = db.execute("SELECT val FROM index_meta WHERE key='library'").fetchone()
    if not old or old["val"] != fingerprint:
        db.execute("DELETE FROM chunks")
        db.execute("DELETE FROM docs WHERE project IS NULL")
        for row in cards:
            db.execute("INSERT INTO docs(kind,title,ref,body) VALUES(%s,%s,%s,%s)", row)
        index(
            db,
            call,
            db.execute("SELECT id,title,body FROM docs ORDER BY id").fetchall(),
        )
        db.execute(
            "INSERT INTO index_meta VALUES('library',%s) ON CONFLICT(key) DO UPDATE SET val=excluded.val",
            (fingerprint,),
        )
        db.execute("DELETE FROM reviews")
        db.execute("DELETE FROM chat_turns")


def retrieve(db, call, pid, question, query, examples=True):
    # Reciprocal rank fusion preserves useful exact matches such as certification names.
    vec = next(vectors(call, ["task: search result | query: " + query[:3200]]))
    terms = list(dict.fromkeys(re.findall(r"[A-Za-z0-9]{3,40}", query.lower())))[:100]
    return db.execute(
        """
    WITH eligible AS (
      SELECT d.id AS doc,d.kind,d.title,d.ref,c.body,c.seq,c.id,
        c.embedding <=> %s::vector AS distance, ts_rank_cd(c.words,websearch_to_tsquery('english',%s)) AS relevance
      FROM docs d JOIN chunks c ON c.doc=d.id
      WHERE (d.project=%s OR d.project IS NULL)
        AND (d.question IS NULL OR d.question=%s)
        AND (d.kind <> 'Example' OR %s)
    ), ranks AS (
      SELECT *, row_number() OVER(PARTITION BY kind ORDER BY distance,id) AS semantic,
        row_number() OVER(PARTITION BY kind ORDER BY relevance DESC,id) AS keyword
      FROM eligible
    ), combined AS (
      SELECT *,row_number() OVER(PARTITION BY kind ORDER BY
       1.0/(20+semantic) + CASE WHEN relevance>0 THEN 1.0/(20+keyword) ELSE 0 END DESC,distance,id) AS pos
      FROM ranks
    ), diverse AS (
      SELECT *, row_number() OVER(PARTITION BY doc ORDER BY pos) AS in_doc
      FROM combined
    ), selected AS (
      SELECT *, row_number() OVER(PARTITION BY kind ORDER BY pos) AS choice
      FROM diverse WHERE kind <> 'Example' OR in_doc=1
    )
    SELECT kind,title,ref,body,seq FROM selected
     WHERE choice <= CASE kind WHEN 'Tender' THEN 5 WHEN 'Evidence' THEN 2 ELSE 3 END
     ORDER BY CASE kind WHEN 'Tender' THEN 1 WHEN 'Evidence' THEN 2 ELSE 3 END,pos,kind
    """,
        (vec, " OR ".join(terms), pid, question, examples),
    ).fetchall()
