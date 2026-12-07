import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def isolated_credentials(monkeypatch, request, tmp_path):
    # Unit tests must never use live credentials or contact provider services.
    if not request.node.get_closest_marker("live"):
        for name in ("GROQ_API_KEY", "GEMINI_API_KEY", "MONGODB_URI"):
            monkeypatch.setenv(name, "unit-test-placeholder")
    get_settings.cache_clear()
    # Only tests/test_observability.py turn capture on, with a fake sink, so no test writes to a database.
    get_settings().observability.enabled = False
    # Older tests script the tool loop for unmatched messages; tests of the retrieval-first path set 'rag_first' themselves.
    get_settings().router['knowledge_path'] = 'agent'
    # Preview files (originals, cached previews, demo bank samples) of a test live in its temporary folder, never in data/obs_files.
    previews = get_settings().observability.previews
    previews.update(files_dir=str(tmp_path / 'obs_files'), sample_dir=str(tmp_path / 'samples'), bank_dirs=[*previews['bank_dirs'], str(tmp_path / 'samples')])
    yield
    get_settings.cache_clear()
