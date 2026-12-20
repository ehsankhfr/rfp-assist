"""Real no-network worker, parser and pgvector with deterministic model responses."""

import base64
import hashlib
import io
import json
import secrets
import subprocess
import zipfile

from scripts.start import Session, local_engine

calls = []
chat_inputs = []
fail_second = False


def model(method, payload):
    if method == "embed":
        return [list(hashlib.sha256(x.encode()).digest()) * 24 for x in payload]
    assert method == "chat"
    if "reply" in payload["schema"]["properties"]:
        chat_inputs.append(payload["input"])
        material = json.loads(payload["input"])
        assert "InternalOrchid" not in payload["input"]
        assert material["sources"]["D"]["body"] == "We deliver."
        if material["message"] == "follow up":
            assert material["history"][0]["message"] == "initial"
        return json.dumps(
            {
                "reply": "Test feedback",
                "suggestion": "Better answer",
                "refs": ["Q", "missing"],
            }
        )
    calls.append(payload)
    independent = "suggestion" not in payload["schema"]["properties"]
    if independent and fail_second:
        return "invalid"
    material = json.loads(payload["input"])
    assert "InternalOrchid" not in payload["input"]
    assert "PrivateHydrangea" in payload["input"]
    assert set(s["kind"] for s in material["sources"].values()) >= {
        "UK procurement",
        "Engineering",
        "Evidence",
    }
    result = {
        "summary": "Separate buyer opinion" if independent else "PrivateCoachCritique",
        "findings": [
            dict(gap="missing", action="check", source="Q", quote="wrong quote"),
            dict(gap="weak", action="improve", source="Q", quote="recovery"),
        ],
    }
    if not independent:
        result["suggestion"] = "PrivateCoachSuggestion"
    return json.dumps(result)


def test(session):
    global fail_second

    def call(op, err=False, **data):
        reply = session.run(dict(op=op, **data))
        if err:
            assert "error" in reply
            return
        assert "value" in reply, reply.get("error")
        return reply["value"]

    call("init", digest="test")
    initial = call("home")
    assert len(initial["library"]) >= 43
    a, b = (call("create", name=n)["id"] for n in ["Customer A", "Customer B"])
    for pid, body in [(a, "PrivateHydrangea"), (b, "InternalOrchid")]:
        call("upload", project=pid, kind="Evidence", name="Test", body=body)
    q = call(
        "add",
        project=a,
        title="Show recovery evidence.",
        draft="We deliver.",
        rubric="Cite evidence",
        cap=30,
    )["id"]
    call(
        "batch",
        project=b,
        choices=[
            dict(title="First", cap=0, rubric="OK"),
            dict(title="Second", cap=4, rubric="Info"),
        ],
    )
    assert len(call("open", project=b)["questions"]) == 2
    params = dict(project=a, id=q, version=1)
    first = call("chat", message="initial", **params)
    assert list(first["refs"]) == ["Q"]
    call("chat", message="follow up", **params)
    assert len(call("conversation", **params)) == 2
    assert call("open", project=a)["questions"][0]["draft"] == "We deliver."
    for op in ("chat", "conversation", "clearChat"):
        call(op, True, project=b, id=q, version=1, message="wrong")
    call("chat", True, **params, message="  ")
    call("chat", True, project=a, id=q, version=0, message="stale")
    call("clearChat", **params)
    assert not call("conversation", **params)
    call("chat", message="initial", **params)
    review = call("review", **params)
    assert len(calls) == 1 and "independent" not in review
    assert review["primary"]["findings"][0]["unverified"]
    assert review["primary"]["findings"][1]["source"] == "Q"
    both = call("review", independent=True, **params)
    assert len(calls) == 3 and "independent" in both
    assert (
        calls[-1]["input"] == calls[-2]["input"]
        and calls[-1]["system"] != calls[-2]["system"]
    )
    assert "PrivateCoach" not in str(calls[-1])
    other = call("add", project=a, title="Another question", draft="We deliver.")["id"]
    other_params = dict(project=a, id=other, version=1)
    for kind in ("Tender", "Evidence"):
        doc = dict(question=other, kind=kind, name=kind, body="Scoped" + kind)
        call("uploadQuestion", True, project=b, **doc)
        call("uploadQuestion", project=a, **doc)
    assert call("conversation", **params)
    assert call("open", project=a)["questions"][0]["review"]
    call("review", independent=True, **other_params)
    call("chat", message="read", **other_params)
    for text in [calls[-1]["input"], calls[-2]["input"], chat_inputs[-1]]:
        assert "ScopedTender" in text and "ScopedEvidence" in text
    call("review", **params)
    call("chat", message="read", **params)
    assert "Scoped" not in calls[-1]["input"] and "Scoped" not in chat_inputs[-1]
    scoped = [d for d in call("open", project=a)["documents"] if d["question"] == other]
    assert len(scoped) == 2
    call("removeDoc", project=a, id=scoped[0]["id"])
    assert not call("conversation", **other_params)
    assert call("conversation", **params)
    assert not call("open", project=a)["questions"][1]["review"]
    call("delete", **other_params)
    assert all(not d["question"] for d in call("open", project=a)["documents"])
    # Old drafts influence only coaching and never count as approved evidence.
    for pid, text in [
        (a, "PriorPattern"),
        (a, "AnotherPattern"),
        (b, "InternalOrchid"),
    ]:
        call(
            "upload",
            project=pid,
            name="Previous customer",
            filename="answer.txt",
            file=base64.b64encode((text + " recovery " * 200).encode()).decode(),
            kind="Example",
        )
    assert not call("conversation", **params)
    pair = call("review", independent=True, **params)
    assert len(pair["examples"]) == 2
    assert all(x["kind"] != "Example" for x in pair["sources"].values())
    coach = json.loads(calls[-2]["input"])
    assert len(coach.pop("writing_examples")) == 2
    assert coach == json.loads(calls[-1]["input"])
    assert "Previous customer" not in calls[-2]["input"]
    assert "PriorPattern" not in calls[-1]["input"]
    assert not call("review", examples=False, **params)["examples"]
    assert "writing_examples" not in calls[-1]["input"]
    for d in call("open", project=a)["documents"]:
        if d["kind"] == "Example":
            call("discover", True, project=a, id=d["id"])
            call("removeDoc", project=a, id=d["id"])
    assert not call("review", **params)["examples"]
    fail_second = True
    partial = call("review", independent=True, **params)
    assert "primary" in partial and "warning" in partial
    call("review", True, project=b, id=q, version=1)
    d = call("open", project=b)["documents"][0]["id"]
    call("read", True, project=a, id=d)
    call("removeDoc", True, project=a, id=d)
    call("save", draft="New text.", **params)
    call("save", True, draft="stale overwrite.", **params)
    assert call("history", project=a, id=q)[0]["draft"] == "We deliver."
    doc = call("export", project=a)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(doc))) as z:
        assert b"New text." in z.read("word/document.xml")
    call(
        "upload",
        project=a,
        kind="Tender",
        name="Readback",
        filename="rfp.docx",
        file=doc,
    )
    added = call("open", project=a)["documents"][-1]["id"]
    assert "New text." in call("read", project=a, id=added)["body"]
    for pid in (a, b):
        call("removeProject", project=pid)
    assert call("home")["projects"] == initial["projects"]
    print("Isolated workflow tests passed.")


if __name__ == "__main__":
    local_engine()
    compose = ["docker", "compose", "-p", "rfp-smoke-" + secrets.token_hex(6)]
    try:
        subprocess.run(
            compose + ["up", "--pull", "never", "--no-build", "--wait", "database"],
            check=True,
        )
        with subprocess.Popen(
            compose + ["run", "--rm", "--pull", "never", "--no-deps", "-T", "worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            encoding="utf-8",
        ) as proc:
            test(Session(proc, model, lambda: None))
    finally:
        # This random Compose project only contains this run's generated fixtures.
        subprocess.run(compose + ["down", "--volumes"], check=True)
