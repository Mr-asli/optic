from __future__ import annotations

import pytest

from optic_research_agent import arxiv as agent_arxiv
from optic_research_monitor import arxiv as monitor_arxiv


@pytest.mark.parametrize("adapter", (agent_arxiv, monitor_arxiv), ids=("agent", "monitor"))
def test_xml_preflight_rejects_excessive_depth_before_tree_parse(adapter, monkeypatch):
    payload = "<feed>" + "<node>" * 65 + "</node>" * 65 + "</feed>"
    monkeypatch.setattr(adapter.ET, "fromstring", lambda *_args, **_kwargs: pytest.fail("tree parse ran before limits"))
    with pytest.raises(adapter._XMLSafetyLimitError, match="nesting"):
        adapter._preflight_xml_structure(payload)


@pytest.mark.parametrize("adapter", (agent_arxiv, monitor_arxiv), ids=("agent", "monitor"))
def test_xml_preflight_rejects_excessive_element_count_before_tree_parse(adapter, monkeypatch):
    payload = "<feed>" + "<node/>" * 50_000 + "</feed>"
    monkeypatch.setattr(adapter.ET, "fromstring", lambda *_args, **_kwargs: pytest.fail("tree parse ran before limits"))
    with pytest.raises(adapter._XMLSafetyLimitError, match="element count"):
        adapter._preflight_xml_structure(payload)


def test_agent_full_fetch_rejects_excessive_depth_before_tree_parse(monkeypatch):
    payload = (
        b"<feed>"
        + b"<node>" * 65
        + b"</node>" * 65
        + b"</feed>"
    )

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit):
            return payload

    monkeypatch.setattr(
        agent_arxiv,
        "_open_no_redirect",
        lambda *args, **kwargs: Response(),
    )
    monkeypatch.setattr(
        agent_arxiv.ET,
        "fromstring",
        lambda *_args, **_kwargs: pytest.fail("ElementTree parsed unsafe XML"),
    )

    with pytest.raises(ValueError, match="safety validation"):
        agent_arxiv.ArxivSource().search("memory", limit=1)


def test_monitor_full_parse_rejects_excessive_depth_before_tree_parse(monkeypatch):
    payload = (
        b'<feed xmlns="http://www.w3.org/2005/Atom">'
        + b"<node>" * 65
        + b"</node>" * 65
        + b"</feed>"
    )

    monkeypatch.setattr(
        monitor_arxiv.ET,
        "fromstring",
        lambda *_args, **_kwargs: pytest.fail("ElementTree parsed unsafe XML"),
    )

    with pytest.raises(monitor_arxiv.ResearchSourceError, match="safety validation"):
        monitor_arxiv.parse_arxiv_feed(payload)


def test_agent_full_fetch_rejects_external_entity_declaration(monkeypatch):
    payload = (
        b'<!DOCTYPE feed [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        b'<feed xmlns="http://www.w3.org/2005/Atom"/>'
    )

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit):
            return payload

    monkeypatch.setattr(
        agent_arxiv,
        "_open_no_redirect",
        lambda *args, **kwargs: Response(),
    )
    monkeypatch.setattr(
        agent_arxiv.ET,
        "fromstring",
        lambda *_args, **_kwargs: pytest.fail("ElementTree parsed XML with external entity"),
    )

    with pytest.raises(ValueError, match="DTD and entity declarations"):
        agent_arxiv.ArxivSource().search("memory", limit=1)


def test_monitor_full_parse_rejects_external_entity_declaration(monkeypatch):
    payload = (
        b'<!DOCTYPE feed [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        b'<feed xmlns="http://www.w3.org/2005/Atom"/>'
    )

    monkeypatch.setattr(
        monitor_arxiv.ET,
        "fromstring",
        lambda *_args, **_kwargs: pytest.fail("ElementTree parsed XML with external entity"),
    )

    with pytest.raises(monitor_arxiv.ResearchSourceError, match="DTD and entity declarations"):
        monitor_arxiv.parse_arxiv_feed(payload)


def test_agent_full_fetch_rejects_malformed_xml(monkeypatch):
    payload = b"<feed><entry></feed>"

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit):
            return payload

    monkeypatch.setattr(
        agent_arxiv,
        "_open_no_redirect",
        lambda *args, **kwargs: Response(),
    )
    monkeypatch.setattr(
        agent_arxiv.ET,
        "fromstring",
        lambda *_args, **_kwargs: pytest.fail(
            "ElementTree should not parse malformed XML after preflight failure"
        ),
    )

    with pytest.raises(ValueError, match="malformed XML"):
        agent_arxiv.ArxivSource().search("memory", limit=1)


@pytest.mark.parametrize(
    "adapter",
    (agent_arxiv, monitor_arxiv),
    ids=("agent", "monitor"),
)
def test_xml_preflight_accepts_exact_maximum_depth(adapter):
    payload = (
        "<feed>"
        + "<node>" * 63
        + "</node>" * 63
        + "</feed>"
    )

    # Root + 63 nested nodes = exactly 64 levels.
    adapter._preflight_xml_structure(payload)


def test_agent_full_fetch_rejects_excessive_element_count_before_tree_parse(
    monkeypatch,
):
    payload = (
        b'<feed xmlns="http://www.w3.org/2005/Atom">'
        + b"<entry/>" * 50_000
        + b"</feed>"
    )

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit):
            return payload

    monkeypatch.setattr(
        agent_arxiv,
        "_open_no_redirect",
        lambda *args, **kwargs: Response(),
    )
    monkeypatch.setattr(
        agent_arxiv.ET,
        "fromstring",
        lambda *_args, **_kwargs: pytest.fail(
            "ElementTree parsed XML before element-count validation"
        ),
    )

    with pytest.raises(ValueError, match="safety validation"):
        agent_arxiv.ArxivSource().search("memory", limit=1)


def test_monitor_full_parse_rejects_excessive_element_count_before_tree_parse(
    monkeypatch,
):
    payload = (
        b'<feed xmlns="http://www.w3.org/2005/Atom">'
        + b"<entry/>" * 50_000
        + b"</feed>"
    )

    monkeypatch.setattr(
        monitor_arxiv.ET,
        "fromstring",
        lambda *_args, **_kwargs: pytest.fail(
            "ElementTree parsed XML before element-count validation"
        ),
    )

    with pytest.raises(
        monitor_arxiv.ResearchSourceError,
        match="safety validation",
    ):
        monitor_arxiv.parse_arxiv_feed(payload)


@pytest.mark.parametrize(
    "content",
    (
        "<!-- literal text: <!DOCTYPE feed> -->",
        "<![CDATA[<!DOCTYPE and <!ENTITY are ordinary text]]>",
    ),
    ids=("comment", "cdata"),
)
def test_agent_full_fetch_accepts_declaration_text_in_comment_or_cdata(
    monkeypatch, content
):
    payload = (
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        f"{content}"
        "</feed>"
    ).encode("utf-8")

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit):
            return payload

    monkeypatch.setattr(
        agent_arxiv,
        "_open_no_redirect",
        lambda *args, **kwargs: Response(),
    )

    assert agent_arxiv.ArxivSource().search("memory", limit=1) == []


@pytest.mark.parametrize(
    "content",
    (
        "<!-- literal text: <!DOCTYPE feed> -->",
        "<![CDATA[<!DOCTYPE and <!ENTITY are ordinary text]]>",
    ),
    ids=("comment", "cdata"),
)
def test_monitor_full_parse_accepts_declaration_text_in_comment_or_cdata(
    content,
):
    payload = (
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        f"{content}"
        "</feed>"
    ).encode("utf-8")

    assert monitor_arxiv.parse_arxiv_feed(payload) == []


@pytest.mark.parametrize(
    "adapter",
    (agent_arxiv, monitor_arxiv),
    ids=("agent", "monitor"),
)
def test_defusedxml_rejects_dtd_when_preflight_is_bypassed(
    adapter,
    monkeypatch,
):
    payload = (
        b'<!DOCTYPE feed [<!ENTITY x "blocked">]>'
        b'<feed xmlns="http://www.w3.org/2005/Atom"/>'
    )

    monkeypatch.setattr(
        adapter,
        "_preflight_xml_structure",
        lambda _text: None,
    )

    if adapter is agent_arxiv:

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return None

            def read(self, limit):
                return payload

        monkeypatch.setattr(
            adapter,
            "_open_no_redirect",
            lambda *args, **kwargs: Response(),
        )

        with pytest.raises(ValueError, match="forbidden DTD or entity"):
            adapter.ArxivSource().search("memory", limit=1)

    else:
        with pytest.raises(
            adapter.ResearchSourceError,
            match="forbidden DTD or entity",
        ):
            adapter.parse_arxiv_feed(payload)
