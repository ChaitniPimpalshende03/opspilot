import pytest

from opspilot.retriever import Retriever, chunk_markdown


def test_chunk_markdown_splits_on_h2():
    chunks = chunk_markdown("x", "# Title\n\n## A\nalpha\n\n## B\nbeta\n")
    assert [(c.heading, c.text) for c in chunks] == [("A", "alpha"), ("B", "beta")]


def test_search_finds_relevant_section(retriever):
    top, score = retriever.search("how do I roll back a bad release")[0]
    assert (top.source, top.heading) == ("deploy", "Rollback procedure")
    assert score > 0


def test_search_returns_nothing_for_gibberish(retriever):
    assert retriever.search("zzzqqq xyzzy") == []


def test_search_empty_query(retriever):
    assert retriever.search("   ") == []


def test_empty_corpus_rejected():
    with pytest.raises(ValueError):
        Retriever([])
