import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import start


class GuardTests(unittest.TestCase):
    def test_interfaces(self):
        lo = "lo0: flags\n inet 127.0.0.1\n inet6 ::1\n"
        self.assertFalse(start.connected(lo + "en0: flags\n status: inactive\n"))
        for info in (
            "en0: flags\n status: active",
            "en1: flags\n inet 10.0.0.3",
            "utun2: flags\n inet6 2001:db8::1",
        ):
            self.assertTrue(start.connected(lo + info))
        self.assertTrue(start.connected(""))
        with (
            patch.object(start.sys, "platform", "darwin"),
            patch.object(start.subprocess, "check_output", return_value=lo + info),
        ):
            self.assertRaises(start.Halt, start.check_offline)

    @patch.object(start, "ollama")
    def test_no_fallback(self, request):
        tags = [dict(name=name, digest="a" * 64) for name in start.MODELS]
        request.return_value = dict(models=tags)
        self.assertEqual(set(start.digests()), set(start.MODELS))
        tags[0]["remote_host"] = "remote"
        self.assertRaises(start.Halt, start.digests)
        tags.clear()
        self.assertRaises(start.Halt, start.digests)
        self.assertRaises(start.Halt, start.inference, "pull", {})
        self.assertTrue(
            all(call.args == ("/api/tags",) for call in request.call_args_list)
        )

    @patch.object(start, "ollama")
    def test_fixed_models(self, request):
        request.return_value = {"embeddings": [[1, 0]]}
        start.inference("embed", ["text"])
        self.assertEqual(request.call_args.args[1]["model"], "embeddinggemma-2:740m")
        request.return_value = {"message": {"content": "{}"}}
        start.inference(
            "chat", dict(system="a", input="b", schema={}, tools=[1], model="xyz")
        )
        path, payload = request.call_args.args
        self.assertEqual(path, "/api/chat")
        self.assertEqual(payload["model"], "gemma4:26b")
        self.assertNotIn("tools", payload)

    @patch.object(start.http.client, "HTTPConnection")
    def test_ollama_error_details_only_for_diagnostics(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 501
        response.read.return_value = b'{"error":"model does not support this request"}'

        with self.assertRaises(start.Halt) as caught:
            start.ollama("/api/chat", {})
        self.assertNotIn("model does not support", str(caught.exception))
        response.read.assert_not_called()

        with self.assertRaises(start.Halt) as caught:
            start.ollama("/api/chat", {}, diagnostics=True)
        self.assertIn("HTTP 501", str(caught.exception))
        self.assertIn("model does not support this request", str(caught.exception))

        response.read.return_value = b"not JSON"
        with self.assertRaises(start.Halt) as caught:
            start.ollama("/api/chat", {}, diagnostics=True)
        self.assertIn("HTTP 501", str(caught.exception))

    def test_requests_require_secret_and_exact_origin(self):
        session = Mock()
        session.run.return_value = {"value": True}
        with start.server(session) as service:
            thread = threading.Thread(target=service.serve_forever, daemon=True)
            thread.start()
            try:

                def post(**changes):
                    headers = {
                        "Origin": "http://" + service.address,
                        "X-Session": service.secret,
                        "Content-Type": "application/json",
                    }
                    headers.update(changes)
                    conn = http.client.HTTPConnection(service.address)
                    conn.request("POST", "/api", json.dumps({"op": "home"}), headers)
                    response = conn.getresponse()
                    self.assertIn(
                        "default-src 'none'",
                        response.headers["Content-Security-Policy"],
                    )
                    response.read()
                    conn.close()
                    return response.status

                self.assertEqual(post(Origin="null"), 403)
                self.assertEqual(post(Host="other.test"), 403)
                self.assertEqual(post(**{"X-Session": ""}), 403)
                session.run.assert_not_called()
                self.assertEqual(post(), 200)
            finally:
                service.shutdown()

    def test_unsigned_update_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertIsNone(start.updates(root))
            (root / "library.json").write_text("[]")
            with patch.object(
                start.subprocess,
                "run",
                side_effect=start.subprocess.CalledProcessError(1, "verify"),
            ):
                self.assertRaises(
                    start.subprocess.CalledProcessError, start.updates, root
                )


if __name__ == "__main__":
    unittest.main()
