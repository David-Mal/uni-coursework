from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph


class State(TypedDict, total=False):
    new_message: str
    messages: list[str]


def build_graph():
    builder = StateGraph(State)
    builder.add_node(
        "append", lambda state: {"messages": [*state.get("messages", []), state["new_message"]]}
    )
    builder.add_edge(START, "append")
    builder.add_edge("append", END)
    return builder


def test_thread_checkpoint_survives_reopen_and_isolates_threads(tmp_path: Path) -> None:
    path = str(tmp_path / "threads.sqlite")
    first = {"configurable": {"thread_id": "first"}}
    second = {"configurable": {"thread_id": "second"}}
    builder = build_graph()
    with SqliteSaver.from_conn_string(path) as saver:
        graph = builder.compile(checkpointer=saver)
        graph.invoke({"new_message": "8 GB laptop"}, first)
        graph.invoke({"new_message": "24 GB workstation"}, second)
    with SqliteSaver.from_conn_string(path) as saver:
        graph = builder.compile(checkpointer=saver)
        assert graph.get_state(first).values["messages"] == ["8 GB laptop"]
        assert graph.get_state(second).values["messages"] == ["24 GB workstation"]
        graph.invoke({"new_message": "RAG system"}, first)
        assert graph.get_state(first).values["messages"] == ["8 GB laptop", "RAG system"]
