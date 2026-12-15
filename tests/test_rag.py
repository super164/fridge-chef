import pytest

from fridgechef.rag import EmbeddingConfigError, get_embeddings


def test_openai_compatible_requires_all_fields():
    with pytest.raises(EmbeddingConfigError, match="EMBEDDING_BASE_URL"):
        get_embeddings({
            "EMBEDDING_BACKEND": "openai_compatible",
            "EMBEDDING_MODEL": "model-x",
        })


def test_unknown_backend_raises():
    with pytest.raises(EmbeddingConfigError, match="EMBEDDING_BACKEND"):
        get_embeddings({"EMBEDDING_BACKEND": "foo"})


def test_openai_compatible_builds_without_network():
    embeddings = get_embeddings({
        "EMBEDDING_BACKEND": "openai_compatible",
        "EMBEDDING_BASE_URL": "https://example.com/v1",
        "EMBEDDING_API_KEY": "sk-test",
        "EMBEDDING_MODEL": "model-x",
    })
    assert embeddings.model == "model-x"
