import pytest

from app.ai_provider import ProviderError
from app.citations import verified_citations


def test_citations_resolve_only_to_retrieved_ids():
    sources = [
        {"kind": "knowledge", "id": "document-1"},
        {"kind": "source", "id": "chunk-2"},
    ]
    assert verified_citations("Use [2] and [1]; see [2] again.", sources) == [
        {"number": 2, "source_id": "chunk-2", "kind": "source"},
        {"number": 1, "source_id": "document-1", "kind": "knowledge"},
    ]
    assert verified_citations("No evidence found.", []) == []
    assert verified_citations("`array[0]` and ```python\nitems[9]\n```", []) == []
    with pytest.raises(ProviderError, match="unsupported source citation"):
        verified_citations("Invented [3]", sources)
    with pytest.raises(ProviderError, match="unsupported source citation"):
        verified_citations("Invented [1]", [])
