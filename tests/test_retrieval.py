"""Tests for retrieval and RAG orchestration."""

from __future__ import annotations

from app.services.rag import RAGService


def test_search_finds_workspace_docs_for_workspace_question(rag_service: RAGService):
    response = rag_service.search(
        question="How do I create a workspace for a new customer?",
        top_k=3,
        min_score=0.05,
    )

    assert response.sources
    assert response.sources[0].document_id == "workspace_api"
    assert "workspace" in response.sources[0].excerpt.lower()


def test_search_finds_usage_docs_for_rate_limit_question(rag_service: RAGService):
    response = rag_service.search(
        question="What is the usage report rate limit?",
        top_k=3,
        min_score=0.05,
    )

    assert response.sources
    assert response.sources[0].document_id == "usage_reports"
    assert "rate" in response.sources[0].excerpt.lower()


def test_ask_returns_grounded_answer_with_sources(rag_service: RAGService):
    response = rag_service.ask(
        question="What headers are required when creating a workspace?",
        top_k=2,
        min_score=0.05,
    )

    assert response.grounded is True
    assert response.answer_mode == "test"
    assert response.model == "fake-llm"
    assert response.sources
    assert "[S1]" in response.answer


def test_ask_without_retrieved_sources_does_not_call_llm(rag_service: RAGService):
    response = rag_service.ask(
        question="What is the payroll policy?",
        top_k=2,
        min_score=0.95,
    )

    assert response.grounded is False
    assert response.answer_mode == "none"
    assert response.sources == []


def test_search_returns_total_indexed_chunks(rag_service: RAGService):
    """The search response should include the total number of indexed chunks."""

    response = rag_service.search(
        question="workspace",
        top_k=1,
        min_score=0.0,
    )

    assert response.total_indexed_chunks > 0


def test_ask_ungrounded_response_includes_total_chunks(rag_service: RAGService):
    """Even an ungrounded response should include the total indexed chunk count."""

    response = rag_service.ask(
        question="nonexistent topic with no matches",
        top_k=1,
        min_score=0.99,
    )

    assert response.grounded is False
    assert response.total_indexed_chunks > 0


def test_ask_without_citations_returns_grounded_false(rag_service: RAGService):
    """If the LLM answer does not cite any source, grounded should be False."""

    from app.services.llm import AnswerResult

    class NoCitationGenerator:
        def generate(self, *, question, sources):
            return AnswerResult(
                answer="I cannot determine this from the available documentation.",
                model="fake-llm",
                answer_mode="test",
            )

    rag_service.answer_generator_factory = NoCitationGenerator

    response = rag_service.ask(
        question="How do I create a workspace for a new customer?",
        top_k=2,
        min_score=0.05,
    )

    assert response.grounded is False
    assert response.sources  # sources were retrieved but not cited


def test_ask_with_bare_source_id_returns_grounded_false(rag_service: RAGService):
    """Bare source IDs like 'S1' without brackets should not count as citations."""

    from app.services.llm import AnswerResult

    class BareCitationGenerator:
        def generate(self, *, question, sources):
            return AnswerResult(
                answer="According to S1, you should use the workspace API.",
                model="fake-llm",
                answer_mode="test",
            )

    rag_service.answer_generator_factory = BareCitationGenerator

    response = rag_service.ask(
        question="How do I create a workspace for a new customer?",
        top_k=2,
        min_score=0.05,
    )

    assert response.grounded is False


def test_ask_with_unknown_citation_returns_grounded_false(rag_service: RAGService):
    """Unknown citation tags like [S99] should not count as grounded."""

    from app.services.llm import AnswerResult

    class UnknownCitationGenerator:
        def generate(self, *, question, sources):
            return AnswerResult(
                answer="The workspace API requires auth [S99].",
                model="fake-llm",
                answer_mode="test",
            )

    rag_service.answer_generator_factory = UnknownCitationGenerator

    response = rag_service.ask(
        question="How do I create a workspace for a new customer?",
        top_k=2,
        min_score=0.05,
    )

    assert response.grounded is False
