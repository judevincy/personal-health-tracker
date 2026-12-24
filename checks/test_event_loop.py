"""Listeners run by Home Assistant must be marked @callback, or they run in a worker thread
and every state update fails. HA cannot be imported here, so this reads the source."""
import ast
import pathlib

BASE = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "personal_health_tracker"


def _decorators(file, name):
    for node in ast.walk(ast.parse((BASE / file).read_text())):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return [getattr(d, "id", None) for d in node.decorator_list]
    raise AssertionError(f"{name} not found in {file}")


def test_listeners_run_in_the_event_loop():
    assert "callback" in _decorators("hub.py", "refresh")
    assert "callback" in _decorators("entity.py", "_handle_update")
    assert "callback" in _decorators("sensor.py", "add_new")
