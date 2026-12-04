import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def isolated_credentials(monkeypatch, request):
    # Unit tests must never use live credentials or contact provider services.
    if not request.node.get_closest_marker("live"):
        for name in ("GROQ_API_KEY", "GEMINI_API_KEY", "MONGODB_URI"):
            monkeypatch.setenv(name, "unit-test-placeholder")
    get_settings.cache_clear()
    # Only tests/test_observability.py turn capture on, with a fake sink, so no test writes to a database.
    get_settings().observability.enabled = False
    # Older tests script the tool loop for unmatched messages; tests of the retrieval-first path set 'rag_first' themselves.
    get_settings().router['knowledge_path'] = 'agent'
    yield
    get_settings.cache_clear()
