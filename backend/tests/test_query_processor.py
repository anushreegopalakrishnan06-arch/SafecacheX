import pytest
from app.services.query.processor import query_processor


def test_clean_and_normalize_text():
    dirty = "  What   is  the   cāchīng   policy?  \t\n  "
    normalized = query_processor.normalize_text(dirty)
    assert normalized == "what is the caching policy?"


def test_intent_extraction_numerical():
    query = "How much does the enterprise tier cost per 1000 tokens?"
    processed = query_processor.process(query)
    assert processed.intent == "NUMERICAL_QUERY"
    assert "1000 tokens" in processed.numerical_values or "1000" in processed.numerical_values


def test_intent_extraction_comparison():
    query = "What is the difference between Postgres and ChromaDB?"
    processed = query_processor.process(query)
    assert processed.intent == "COMPARISON"
    assert "Postgres" in processed.entities
    assert "ChromaDB" in processed.entities


def test_entity_and_numerical_extraction():
    query = "In 2024, Acme Corp reported a 25% revenue increase in Europe."
    processed = query_processor.process(query)
    assert "2024" in processed.numerical_values
    assert "25%" in processed.numerical_values
    assert "Acme Corp" in processed.entities
    assert "Europe" in processed.entities
