"""One transaction per command. Only this process has access to the database socket."""

import json
import re
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .documents import Problem, export, extract
from .retrieval import bootstrap, index, split
from .review import chat, discover, review


def send(value):
    print(json.dumps(value, ensure_ascii=True), flush=True)


def infer(method, payload):
    send({"call": method, "payload": payload})
    reply = json.loads(input())
    if "error" in reply:
        raise Problem(reply["error"])
    return reply["value"]


def clean(data, key, limit, required=False):
    value = data.get(key, "")
    if (
        not isinstance(value, str)
        or len(value) > limit
        or re.search(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", value)
    ):
        raise Problem(
            f"Check {key}. The limit is {limit:,} characters and plain text only."
        )
    if required and not value.strip():
        raise Problem(f"Please enter {key}.")
    return value


def one(db, statement, *params):
    row = db.execute(statement, params).fetchone()
    if row is None:
        raise Problem("Item unavailable in this project. Refresh the page.")
    return row


def project(db, pid):
    result = one(db, "SELECT * FROM projects WHERE id=%s", pid)
    result["questions"] = db.execute(
        """SELECT q.*,r.result AS review FROM questions q
       LEFT JOIN reviews r ON r.question=q.id WHERE q.project=%s ORDER BY q.id""",
        (pid,),
    ).fetchall()
    result["documents"] = db.execute(
        """SELECT id,title,kind,question,length(body) AS size FROM docs
       WHERE project=%s ORDER BY id""",
        (pid,),
    ).fetchall()
    return result


def execute(db, data, call=infer):
    op = data["op"]
    if op == "home":
        return {
            "projects": db.execute(
                "SELECT id,name FROM projects ORDER BY id DESC"
            ).fetchall(),
            "library": db.execute(
                "SELECT id,title,kind,ref,body FROM docs WHERE project IS NULL ORDER BY kind,title"
            ).fetchall(),
        }
    if op == "create":
        return one(
            db,
            "INSERT INTO projects(name,brief) VALUES(%s,%s) RETURNING *",
            clean(data, "name", 140, True),
            clean(data, "brief", 6000),
        )
    pid = int(data["project"])
    p = one(db, "SELECT * FROM projects WHERE id=%s", pid)
    if op == "open":
        return project(db, pid)
    if op == "export":
        return export(project(db, pid))
    if op == "removeProject":
        db.execute("DELETE FROM projects WHERE id=%s", (pid,))
        return True
    scope = None
    if op == "brief":
        db.execute(
            "UPDATE projects SET name=%s,brief=%s WHERE id=%s",
            (clean(data, "name", 140, True), clean(data, "brief", 6000), pid),
        )
    elif op in ("upload", "uploadQuestion"):
        if op == "uploadQuestion":
            if data["kind"] not in ("Tender", "Evidence"):
                raise Problem("Select a client document or approved evidence.")
            scope = one(
                db, "SELECT id FROM questions WHERE project=%s AND id=%s",
                pid, int(data["question"]),
            )["id"]
        title = clean(data, "name", 230, True)
        body = (
            extract(clean(data, "filename", 255) or title, data["file"])
            if data.get("file")
            else data.get("body", "")
        )
        body = clean({"body": body}, "body", 300000, True)
        kind = data["kind"]
        if kind not in ("Tender", "Evidence", "Example"):
            raise Problem("Select a private document type.")
        doc = one(
            db,
            "INSERT INTO docs(project,question,kind,title,ref,body) VALUES(%s,%s,%s,%s,'Project file',%s) RETURNING *",
            pid,
            scope,
            kind,
            title,
            body,
        )
        index(db, call, [doc])
    elif op == "removeDoc":
        scope = one(
            db,
            "DELETE FROM docs WHERE project=%s AND id=%s RETURNING question",
            pid,
            int(data["id"]),
        )["question"]
    elif op == "read":
        return one(
            db, "SELECT * FROM docs WHERE project=%s AND id=%s", pid, int(data["id"])
        )
    elif op == "discover":
        text = p["brief"]
        if data.get("id"):
            text = one(
                db,
                "SELECT body FROM docs WHERE project=%s AND id=%s AND kind='Tender'",
                pid,
                int(data["id"]),
            )["body"]
        found = {}
        for part in split(text, 12000, 500):
            for q in discover(call, part):
                found[q["title"].strip().lower()] = q
        return list(found.values())
    elif op == "batch":
        choices = data.get("choices")
        if not isinstance(choices, list) or not 1 <= len(choices) <= 150:
            raise Problem("Select between one and 150 questions.")
        return [
            execute(
                db,
                {
                    "op": "add",
                    "project": pid,
                    "title": item["title"],
                    "rubric": item["rubric"],
                    "cap": item["cap"],
                },
                call,
            )
            for item in choices
        ]
    elif op in ("add", "edit"):
        fields = (
            clean(data, "title", 3000, True),
            clean(data, "rubric", 4000),
            int(data.get("cap", 0)),
        )
        if fields[2] < 0 or fields[2] > 100000:
            raise Problem("Invalid word limit.")
        if op == "add":
            return one(
                db,
                """INSERT INTO questions(project,title,rubric,cap,draft) VALUES(%s,%s,%s,%s,%s)
                RETURNING id""",
                pid,
                *fields,
                clean(data, "draft", 24000),
            )
        one(
            db,
            """UPDATE questions SET title=%s,rubric=%s,cap=%s,version=version+1
            WHERE project=%s AND id=%s AND version=%s RETURNING id""",
            *fields,
            pid,
            int(data["id"]),
            int(data["version"]),
        )
        db.execute("DELETE FROM chat_turns WHERE question=%s", (int(data["id"]),))
        db.execute("DELETE FROM reviews WHERE question=%s", (int(data["id"]),))
        return True
    else:
        q = one(
            db,
            "SELECT * FROM questions WHERE project=%s AND id=%s",
            pid,
            int(data["id"]),
        )
        if op == "history":
            return db.execute(
                """SELECT version,draft,to_char(saved,'YYYY-MM-DD HH24:MI') AS saved
                FROM history WHERE question=%s ORDER BY version DESC""",
                (q["id"],),
            ).fetchall()
        if q["version"] != int(data["version"]):
            raise Problem(
                "Another tab updated this answer. Copy your text before reloading."
            )
        if op == "conversation":
            return db.execute(
                """SELECT version,message,reply,suggestion,refs FROM chat_turns
                WHERE question=%s ORDER BY id""",
                (q["id"],),
            ).fetchall()
        if op == "clearChat":
            db.execute("DELETE FROM chat_turns WHERE question=%s", (q["id"],))
            return True
        if op == "chat":
            return chat(
                db,
                call,
                p,
                q,
                clean(data, "message", 2000, True).strip(),
                data.get("examples") is True,
            )
        if op == "delete":
            db.execute("DELETE FROM questions WHERE id=%s", (q["id"],))
            return True
        if op == "save":
            draft = clean(data, "draft", 24000)
            if draft != q["draft"]:
                db.execute(
                    "INSERT INTO history(question,version,draft) VALUES(%s,%s,%s)",
                    (q["id"], q["version"], q["draft"]),
                )
                db.execute(
                    "UPDATE questions SET draft=%s,version=version+1 WHERE id=%s",
                    (draft, q["id"]),
                )
                db.execute("DELETE FROM reviews WHERE question=%s", (q["id"],))
                return q["version"] + 1
            return q["version"]
        if op == "review":
            result = review(
                db,
                call,
                p,
                q,
                data.get("independent") is True,
                examples=data.get("examples", True) is True,
            )
            db.execute(
                """INSERT INTO reviews(question,result) VALUES(%s,%s)
              ON CONFLICT(question) DO UPDATE SET result=excluded.result""",
                (q["id"], Jsonb(result)),
            )
            return result
        raise Problem("Unknown operation.")
    if scope is not None:
        db.execute("DELETE FROM chat_turns WHERE question=%s", (scope,))
        db.execute("DELETE FROM reviews WHERE question=%s", (scope,))
        return True
    db.execute(
        "DELETE FROM chat_turns WHERE question IN (SELECT id FROM questions WHERE project=%s)",
        (pid,),
    )
    # Changes to the reference material invalidate all cached reviews in this project.
    db.execute(
        "DELETE FROM reviews WHERE question IN (SELECT id FROM questions WHERE project=%s)",
        (pid,),
    )
    return True


def main():
    if {d.name for d in Path("/sys/class/net").iterdir()} != {"lo"}:
        raise SystemExit("Worker requires network_mode: none")
    with psycopg.connect(
        "host=/var/run/postgresql dbname=tenders user=writer",
        row_factory=dict_row,
        autocommit=True,
    ) as db:
        ready = False
        for line in sys.stdin:
            try:
                data = json.loads(line)
                with db.transaction():
                    if not ready:
                        if data.get("op") != "init":
                            raise Problem("Initialise the library first.")
                        bootstrap(db, infer, data["digest"], data.get("notes"))
                        ready = True
                        value = True
                    else:
                        value = execute(db, data)
                send({"value": value})
            except Problem as e:
                send({"error": str(e)})
            except Exception as e:
                send(
                    {
                        "error": f"Could not complete operation ({type(e).__name__}). No changes saved."
                    }
                )


if __name__ == "__main__":
    main()
