from __future__ import annotations

from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import urllib.error
import urllib.request

import pytest

from optic_research_agent import arxiv as agent_arxiv
from optic_research_monitor import arxiv as monitor_arxiv


ADAPTERS = (agent_arxiv, monitor_arxiv)
REDIRECT_CODES = (301, 302, 307, 308)


class _RedirectHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    request_counts: Counter[str]
    redirect_code: int

    def do_GET(self) -> None:
        self.request_counts[self.path] += 1
        if self.path == "/start":
            self.send_response(self.redirect_code)
            self.send_header("Location", "/destination")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return


@pytest.mark.parametrize("adapter", ADAPTERS, ids=("agent", "monitor"))
@pytest.mark.parametrize("status", REDIRECT_CODES)
def test_no_redirect_handler_and_opener_never_request_destination(adapter, status, monkeypatch):
    handler = adapter._NoRedirect()
    request = urllib.request.Request("http://origin.invalid/start")
    assert handler.redirect_request(
        request, None, status, "redirect", {"Location": "http://destination.invalid/"},
        "http://destination.invalid/",
    ) is None

    counts: Counter[str] = Counter()

    class LocalRedirectHandler(_RedirectHandler):
        request_counts = counts
        redirect_code = status

    with ThreadingHTTPServer(("127.0.0.1", 0), LocalRedirectHandler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        build_opener = urllib.request.build_opener
        attached_handlers: list[object] = []

        def tracked_build_opener(*handlers):
            attached_handlers.extend(handlers)
            return build_opener(*handlers)

        monkeypatch.setattr(adapter.urllib.request, "build_opener", tracked_build_opener)
        local_request = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/start")
        try:
            with pytest.raises(urllib.error.HTTPError) as caught:
                adapter._open_no_redirect(local_request, timeout=2.0)
        finally:
            server.shutdown()
            thread.join(timeout=2.0)

    assert caught.value.code == status
    caught.value.close()
    assert adapter._NoRedirect in attached_handlers or any(
        isinstance(item, adapter._NoRedirect) for item in attached_handlers
    )
    assert counts["/start"] == 1
    assert counts["/destination"] == 0
