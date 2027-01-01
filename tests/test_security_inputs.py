import json,random,unittest
from procurement.source import strict_json,decode_package
from procurement.http_boundary import LocalServer
from http.server import BaseHTTPRequestHandler
from unittest.mock import patch
class SecurityInputTests(unittest.TestCase):
    def test_nonfinite_and_depth(self):
        for raw in ('{"releases":[1e999]}','{"releases":[-1e999]}','{"releases":'+ '['*80+'0'+']'*80+'}'):
            with self.assertRaises(ValueError):decode_package(raw)
    def test_random_malformed_inputs_fail_closed(self):
        rng=random.Random(42)
        for _ in range(500):
            raw=bytes(rng.randrange(256) for _ in range(rng.randint(1,100)))
            try:result=decode_package(raw)
            except (ValueError,UnicodeError):continue
            self.assertIsInstance(result["releases"],list)
    def test_thread_limit_refuses_without_starting_worker(self):
        with LocalServer(("127.0.0.1",0),BaseHTTPRequestHandler) as server:
            for _ in range(16):self.assertTrue(server._slots.acquire(blocking=False))
            with patch.object(server,"shutdown_request") as close:
                server.process_request(object(),("127.0.0.1",1));close.assert_called_once()
            for _ in range(16):server._slots.release()
    def test_slots_return_after_worker_exception(self):
        from http.server import ThreadingHTTPServer
        with LocalServer(("127.0.0.1",0),BaseHTTPRequestHandler) as server:
            self.assertTrue(server._slots.acquire())
            with patch.object(ThreadingHTTPServer,"process_request_thread",side_effect=RuntimeError):
                with self.assertRaises(RuntimeError):server.process_request_thread(object(),("127.0.0.1",1))
            for _ in range(16):self.assertTrue(server._slots.acquire(blocking=False))
            for _ in range(16):server._slots.release()

    def test_expected_disconnect_only_suppressed(self):
        from http.server import ThreadingHTTPServer
        with LocalServer(("127.0.0.1",0),BaseHTTPRequestHandler) as server:
            with patch.object(ThreadingHTTPServer,"handle_error") as parent:
                try:raise BrokenPipeError()
                except BrokenPipeError:server.handle_error(None,None)
                parent.assert_not_called()
                try:raise RuntimeError()
                except RuntimeError:server.handle_error(None,None)
                parent.assert_called_once()
