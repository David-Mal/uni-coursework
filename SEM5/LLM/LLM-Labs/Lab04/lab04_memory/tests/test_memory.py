from pathlib import Path

import pytest

from lab04_memory.memory import FactStore, MemoryWiki, memory_context


def test_facts_survive_reopening_and_are_isolated(tmp_path: Path) -> None:
    path = tmp_path / "memory.sqlite"
    FactStore(path).remember("atlas", "deployment", "local only", "thread-a:1")
    reopened = FactStore(path)
    assert reopened.recall("atlas")[0].value == "local only"
    assert reopened.recall("lyra") == []


def test_correction_replaces_current_fact_but_keeps_provenance(tmp_path: Path) -> None:
    store = FactStore(tmp_path / "memory.sqlite")
    store.remember("atlas", "deployment", "local only", "thread-a:1")
    store.remember("atlas", "deployment", "hosted allowed", "thread-b:1")
    assert [fact.value for fact in store.recall("atlas")] == ["hosted allowed"]
    assert [fact.version for fact in store.history("atlas", "deployment")] == [1, 2]
    again = store.remember("atlas", "deployment", "hosted allowed", "thread-b:1")
    assert again.version == 2
    assert len(store.history("atlas", "deployment")) == 2


def test_forget_removes_current_fact(tmp_path: Path) -> None:
    store = FactStore(tmp_path / "memory.sqlite")
    store.remember("atlas", "preference", "short answers", "thread-a:2")
    assert store.forget("atlas", "preference")
    assert store.recall("atlas") == []
    assert len(store.history("atlas", "preference")) == 1  # historical erasure is the student extension


def test_context_is_bounded(tmp_path: Path) -> None:
    store = FactStore(tmp_path / "memory.sqlite")
    store.remember("atlas", "a", "first", "source-1")
    store.remember("atlas", "b", "second", "source-2")
    context = memory_context(store.recall("atlas"), max_facts=1)
    assert "first" in context and "second" not in context


def test_wiki_links_and_lint(tmp_path: Path) -> None:
    wiki = MemoryWiki(tmp_path / "wiki")
    wiki.write_page("project-atlas", "Project Atlas", "A course project.", links=["deployment"], sources=["brief:1"])
    assert wiki.lint()["broken_links"] == ["deployment"]
    wiki.write_page("deployment", "Deployment", "A hosted model is allowed.", links=["project-atlas"], sources=["thread-b:1"])
    assert wiki.lint() == {"broken_links": [], "orphan_pages": []}
    assert wiki.neighbours("project-atlas") == ["deployment"]
    with pytest.raises(ValueError):
        wiki.write_page("../secret", "Bad", "Unsafe", links=[], sources=["x"])
