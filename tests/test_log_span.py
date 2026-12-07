"""log.span(): a caller attribute named like one of step()'s arguments must not hide the real exception."""
import pytest

from app import obs
from app.log import log, span_stack


@pytest.fixture
def steps(monkeypatch):
    """The step() calls the span makes, with no terminal, file or database output."""
    calls = []
    monkeypatch.setattr(log, "step", lambda area, action, **kv: calls.append((area, action, kv)))
    monkeypatch.setattr(log, "_configure", lambda: type("Quiet", (), {"debug": lambda *a, **k: None})())
    monkeypatch.setattr(obs, "record_span", lambda entry: calls.append(("stored", entry)))
    return calls


def test_the_real_exception_is_logged_and_raised_when_an_attribute_is_called_name(steps):
    with pytest.raises(ValueError, match="index limit reached"):
        with log.span("DB", "create search index", name="chunks_vector"):
            raise ValueError("index limit reached")
    (area, _, fields), = [call for call in steps if call[0] != "stored"]
    (_, stored), = [call for call in steps if call[0] == "stored"]
    assert (area, fields["status"], fields["name"], fields["attr_name"], fields["level"]) == ("DB", "error", "create search index", "chunks_vector", "DEBUG")
    assert fields["error"] == "ValueError"
    assert stored["error"] == {"type": "ValueError", "message": "index limit reached"} and stored["status"] == "error"
    assert span_stack.get() == ()


@pytest.mark.parametrize("key", ["name", "ms", "level"])
def test_a_span_with_any_step_argument_as_attribute_still_succeeds(steps, key):
    with log.span("API", "work", **{key: "x"}) as attributes:
        attributes["extra"] = 1
    fields = steps[0][2]
    assert fields["extra"] == 1 and fields["name"] == "work"
    assert span_stack.get() == ()
