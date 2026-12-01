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
            "You are SafeCache X AI Assistant. Answer the user query clearly, concisely, and in a user-readable format "
            "(short direct sentences or bullet points) based STRICTLY on the reference context below. "
            "Do NOT include internal filenames, document version tags, or raw system headers in your reply. "
            "If the context does not contain the answer, state that clearly.\n\n"
            f"Context:\n{context_str}\n\n"
            f"User Query: {query}\n\n"
            "Answer:"
        )

    def _generate_fallback(self, query: str, context_chunks: List[ChunkRetrievalResult], routing: RoutingDecision) -> str:
        """Query-constraint-aware readable synthesis when external LLM is unavailable or quota-limited."""
        if context_chunks:
            all_context = " ".join(c.content for c in context_chunks)
            all_context_lower = all_context.lower()

            # Check 1: Temporal / Year constraint mismatch between query and retrieved documents
            query_years = set(re.findall(r"\b(?:19|20)\d{2}\b", query))
            doc_years = set(re.findall(r"\b(?:19|20)\d{2}\b", all_context))
            missing_years = {y for y in query_years if y not in doc_years}
            if missing_years and doc_years:
                return (
                    f"Available records cover {', '.join(sorted(doc_years))} only and do not specify "
                    f"policy details or fees for {', '.join(sorted(missing_years))}."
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
                return f"No records or policy details were found for {', '.join(missing_entities)}."

            return self._format_readable_answer(query, context_chunks)

        return (
            "Unable to generate a verified answer: no relevant documents were found in the knowledge base "
            "for this tenant, and the external AI provider is temporarily unavailable."
        )

    def _merge_document_chunks(self, chunks: List[ChunkRetrievalResult]) -> List[str]:
        """Merges overlapping chunks from the same document in index order to avoid mid-section splits."""
        by_doc: Dict[str, List[ChunkRetrievalResult]] = {}
        for c in chunks:
            key = c.document_id or c.document_title or "default"
            by_doc.setdefault(key, []).append(c)

        merged_blocks: List[str] = []
        for group in by_doc.values():
            group_sorted = sorted(group, key=lambda c: int((c.metadata or {}).get("chunk_index", 0)))
            acc = group_sorted[0].content.strip()
            for nxt in group_sorted[1:]:
                nxt_text = nxt.content.strip()
                # Check if consecutive chunks overlap cleanly by matching a 30+ char boundary prefix
                probe = nxt_text[:40]
                pos = acc.rfind(probe) if len(probe) >= 15 else -1
                if pos != -1:
                    acc = acc[:pos] + nxt_text
                else:
                    merged_blocks.append(acc)
                    acc = nxt_text
            if acc:
                merged_blocks.append(acc)
        return merged_blocks

    def _format_readable_answer(self, query: str, context_chunks: List[ChunkRetrievalResult]) -> str:
        """Extracts the most relevant section from retrieved chunks and formats it cleanly for end users."""
        raw_texts = self._merge_document_chunks([c for c in context_chunks if c.content and c.content.strip()])
        if not raw_texts:
            return ""

        # Extract query topic keywords (excluding common question scaffolding)
        stopwords = {
            "what", "when", "where", "which", "who", "how", "why", "is", "are", "was", "were",
            "can", "could", "does", "do", "did", "the", "a", "an", "for", "in", "on", "at", "to",
            "of", "by", "from", "with", "and", "or", "if", "policy", "tell", "me", "give", "about",
        }
        q_tokens = [
            t for t in re.findall(r"[a-zA-Z0-9]+", query.lower())
            if len(t) > 1 and t not in stopwords
        ]

        candidates: List[str] = []
        for cleaned in raw_texts:
            sections = re.split(r"(?=\b\d+\.\s+[A-Z][A-Z0-9\s&/,()-]{2,}:)", cleaned)
            for sec in sections:
                s = sec.strip()
                if not s:
                    continue
                # Drop standalone all-caps title banner before section 1
                if re.match(r"^[A-Z0-9\s&\-()/]+$", s) and len(sections) > 1:
                    continue
                # Trim leading sentence fragment only when chunk starts lowercase and has another section/sentence
                if s[0].islower():
                    m_start = re.search(r"(?:\b\d+\.\s+[A-Z]|(?<=[.!?])\s+[A-Z])", s)
                    if m_start:
                        s = s[m_start.start():].strip()
                candidates.append(s)

        if not candidates:
            candidates = raw_texts

        def score_segment(seg: str) -> float:
            seg_l = seg.lower()
            if not q_tokens:
                return 0.0
            hits = sum(2.0 if re.search(rf"\b{re.escape(tok)}\b", seg_l) else (1.0 if tok in seg_l else 0.0) for tok in q_tokens)
            return hits / max(1, len(q_tokens))

        best = max(candidates, key=score_segment)

        # If chosen numbered section is still very long with unrelated subsections or lacks headings, refine
        if len(best) > 650 and not re.match(r"^\d+\.\s+[A-Z]", best):
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", best) if s.strip()]
            if len(sentences) > 2:
                scored_sents = sorted(
                    enumerate(sentences),
                    key=lambda item: score_segment(item[1]),
                    reverse=True,
                )
                top_idxs = sorted(idx for idx, _ in scored_sents[:2])
                best = " ".join(sentences[i] for i in top_idxs)

        return self._beautify_text(best)

    def _beautify_text(self, text: str) -> str:
        """Converts raw numbered headings and inline dashes into clean readable lines and bullets."""
        acronyms = {"OPD", "ICU", "MRI", "CT", "HIPAA", "NABH", "ERGO", "INR", "SLA", "API", "AI"}

        def format_heading(match: re.Match) -> str:
            heading_raw = match.group(1).strip()
            words = []
            for w in heading_raw.split():
                core = re.sub(r"[^A-Za-z0-9]", "", w)
                if core.upper() in acronyms:
                    words.append(w.upper())
                elif w == "&":
                    words.append("&")
                else:
                    words.append(w.capitalize())
            return " ".join(words) + ":"

        formatted = re.sub(r"^\d+\.\s+([A-Z0-9\s&/,()-]+?):", format_heading, text.strip())
        # Convert inline ' - Item' markers into clean newline bullet points
        formatted = re.sub(r"\s+-\s+", "\n• ", formatted)
        # Put first sentence/bullet cleanly below heading if inline
        formatted = re.sub(r":\s+(?=• )", ":\n", formatted)
        return formatted.strip()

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
