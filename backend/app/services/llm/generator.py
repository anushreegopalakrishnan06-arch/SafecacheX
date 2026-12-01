import re
import time
import uuid
import logging
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session
import httpx

from app.core.config import settings
from app.models.entities import ModelExecutionLog, CostRecord
from app.schemas.router import RoutingDecision
from app.schemas.rag import ChunkRetrievalResult

logger = logging.getLogger("safecache.llm_generator")


class LLMAnswerGenerator:
    """
    Module 10: Answer Generation Engine.
    Executes the routed LLM (Google Gemini or Local Fallback) with
    grounded knowledge context, tracks token usage, execution latency, and dollar cost.
    """

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY

    def generate(
        self,
        db: Session,
        request_id: str,
        query: str,
        routing: RoutingDecision,
        context_chunks: List[ChunkRetrievalResult],
        tenant_id: str = "default-tenant",
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Executes answer generation with the selected model.
        Returns: (answer_text, execution_metrics)
        """
        start_time = time.perf_counter()

        # Build context prompt
        prompt = self._build_prompt(query, context_chunks)
        model_name = routing.selected_model
        answer = None
        status = "SUCCESS"
        error_msg = None
        input_tokens = len(prompt.split())
        output_tokens = 0

        # Attempt Gemini API if model belongs to google provider and key is configured
        if routing.provider == "google" and settings.GEMINI_API_KEY:
            try:
                answer, in_tok, out_tok = self._call_gemini(model_name, prompt)
                if in_tok:
                    input_tokens = in_tok
                if out_tok:
                    output_tokens = out_tok
                else:
                    output_tokens = len(answer.split())
                logger.info(f"Gemini API returned response for request {request_id} via {model_name}")
            except Exception as e:
                logger.warning(f"Gemini API call failed ({e}). Activating fallback chain: {routing.fallback_models}")
                status = "FALLBACK"
                error_msg = str(e)
                answer = self._generate_fallback(query, context_chunks, routing)
                output_tokens = len(answer.split())
        else:
            # Local fallback execution
            logger.info(f"Executing via local generator for model {model_name} (API key present: {bool(settings.GEMINI_API_KEY)})")
            answer = self._generate_fallback(query, context_chunks, routing)
            output_tokens = len(answer.split())

        duration_ms = (time.perf_counter() - start_time) * 1000

        # Compute cost
        cost = self._calculate_cost(model_name, input_tokens, output_tokens, status == "FALLBACK")

        # Record in ModelExecutionLog
        exec_log = ModelExecutionLog(
            id=str(uuid.uuid4()),
            request_id=request_id,
            model_name=model_name if status == "SUCCESS" else f"{model_name}->local-fallback",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            execution_time_ms=round(duration_ms, 2),
            cost=round(cost, 6),
            status=status,
            error_message=error_msg,
        )
        db.add(exec_log)

        # Record Cost Record
        total_op = round(cost + 0.00013, 6)
        cf_cost = 0.005
        cost_rec = CostRecord(
            id=str(uuid.uuid4()),
            request_id=request_id,
            tenant_id=tenant_id,
            llm_cost=round(cost, 6),
            embedding_cost=0.00002,
            vector_retrieval_cost=0.00005,
            verification_cost=0.00005,
            storage_cost=0.00001,
            total_operational_cost=total_op,
            counterfactual_cost=cf_cost,
            savings=round(max(0.0, cf_cost - total_op), 6),
        )
        db.add(cost_rec)
        db.commit()

        metrics = {
            "model_used": exec_log.model_name,
            "status": status,
            "latency_ms": round(duration_ms, 2),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": round(cost, 6),
        }

        return answer, metrics

    def _call_gemini(self, model_name: str, prompt: str) -> Tuple[str, int, int]:
        """Invokes Gemini using official SDK with direct HTTP REST fallback."""
        key = settings.GEMINI_API_KEY
        clean_model = "gemini-flash-latest"
        if "pro" in model_name:
            clean_model = "gemini-pro-latest"
        elif "2.0" in model_name or "2.5" in model_name:
            clean_model = "gemini-2.5-flash"

        # Direct HTTP REST call to Google Generative Language API
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent?key={key}"
        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 1024,
            }
        }

        with httpx.Client(timeout=8.0) as client:
            resp = client.post(url, json=payload)
            if resp.status_code != 200:
                raise RuntimeError(f"Gemini API error ({resp.status_code}): {resp.text}")

            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                raise RuntimeError("No candidate response generated by Gemini API")

            content_parts = candidates[0].get("content", {}).get("parts", [])
            answer_text = "".join(part.get("text", "") for part in content_parts).strip()

            usage = data.get("usageMetadata", {})
            in_tokens = usage.get("promptTokenCount", 0)
            out_tokens = usage.get("candidatesTokenCount", 0)

            return answer_text, in_tokens, out_tokens

    def _build_prompt(self, query: str, context_chunks: List[ChunkRetrievalResult]) -> str:
        """Constructs context-grounded prompt."""
        if not context_chunks:
            return (
                f"You are SafeCache X AI Middleware. Answer the user query clearly, accurately, and concisely.\n\n"
                f"User Query: {query}\n\nAnswer:"
            )

        context_str = "\n\n".join(
            f"--- Document: {c.document_title} (v{c.document_version}) ---\n{c.content}"
            for c in context_chunks
        )

        return (
            f"You are SafeCache X AI Middleware. Answer the user query based STRICTLY on the verified context documents below. "
            f"Do not hallucinate facts not present in the source documents. If the context does not contain the answer, state that clearly.\n\n"
            f"Context Documents:\n{context_str}\n\n"
            f"User Query: {query}\n\n"
            f"Grounded Answer:"
        )

    def _generate_fallback(self, query: str, context_chunks: List[ChunkRetrievalResult], routing: RoutingDecision) -> str:
        """Query-constraint-aware deterministic synthesis when external LLM is unavailable or quota-limited."""
        if context_chunks:
            top_chunk = context_chunks[0]
            all_context = " ".join(c.content for c in context_chunks)
            all_context_lower = all_context.lower()

            # Check 1: Temporal / Year constraint mismatch between query and retrieved documents
            query_years = set(re.findall(r"\b(?:19|20)\d{2}\b", query))
            doc_years = set(re.findall(r"\b(?:19|20)\d{2}\b", all_context))
            missing_years = {y for y in query_years if y not in doc_years}
            if missing_years and doc_years:
                return (
                    f"The reference document '{top_chunk.document_title}' (v{top_chunk.document_version}) "
                    f"only contains policy data for {', '.join(sorted(doc_years))} and does not specify "
                    f"information or fees for {', '.join(sorted(missing_years))}."
                )

            # Check 2: Named Entity mismatch (e.g. querying Apollo Hospital when docs only cover Sunrise Hospital)
            ignore_caps = {
                "What", "When", "Where", "Which", "Who", "How", "Why", "Is", "Are", "Was", "Were",
                "Can", "Could", "Does", "Do", "Did", "The", "For", "In", "On", "At", "To", "Of",
                "Hospital", "Clinic", "Center", "Policy", "Fee", "Fees", "Plan", "Plans"
            }
            query_entities = [
                w for w in re.findall(r"\b[A-Z][a-zA-Z0-9_-]{2,}\b", query)
                if w not in ignore_caps
            ]
            missing_entities = [ent for ent in query_entities if ent.lower() not in all_context_lower]
            if missing_entities:
                return (
                    f"The reference document '{top_chunk.document_title}' (v{top_chunk.document_version}) "
                    f"does not contain records or policy details for '{', '.join(missing_entities)}'."
                )

            return (
                f"Based on verified source documentation '{top_chunk.document_title}' (v{top_chunk.document_version}): "
                f"{top_chunk.content}"
            )

        return (
            "Unable to generate a verified answer: no relevant documents were found in the knowledge base "
            "for this tenant, and the external AI provider is temporarily unavailable."
        )

    def _calculate_cost(self, model_name: str, in_tokens: int, out_tokens: int, is_fallback: bool) -> float:
        if is_fallback:
            return 0.0
        if "pro" in model_name:
            in_rate = 0.00125 / 1000.0
            out_rate = 0.0050 / 1000.0
        else:
            in_rate = 0.000075 / 1000.0
            out_rate = 0.00030 / 1000.0
        return (in_tokens * in_rate) + (out_tokens * out_rate)


llm_generator = LLMAnswerGenerator()
