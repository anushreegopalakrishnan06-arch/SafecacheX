# SafeCache X

**Trust-Aware, Cost-Optimized and Self-Adaptive Semantic Caching Middleware for LLM Applications**

---

## 1. Vision & Architecture

SafeCache X sits between user applications and Large Language Models (LLMs) to eliminate redundant API calls, enforce tenant boundaries, safeguard user privacy, detect wrong/outdated semantic cache entries, and route requests to optimal LLMs while maintaining grounded trust verification.

### System Flow
```text
Client Application 
   │
   ▼
[Module 1] API Gateway (Request ID, Rate Limiter, Structured Audit)
   │
   ▼
[Module 2] Privacy & Security Gate (PII Detection/Masking, Tenant Isolation)
   │
   ▼
[Module 3] Query Processor (Text Normalization, Intent & Entity Extraction)
   │
   ▼
[Module 4] Semantic Cache Engine (ChromaDB Vector Retrieval & Admission)
   │
   ▼
[Module 5] Multi-Dimensional Similarity Analysis (Phase 3)
   │
   ├─────────── Cache Hit ───────────► [Module 6] Trust Decision Orchestrator (TDO)
   │
   └─────────── Cache Miss ──────────► [Module 8] Adaptive Model Router (Cheap/Powerful/Local)
                                             │
                                             ▼
                                       [Module 9] RAG / Knowledge Retrieval
                                             │
                                             ▼
                                       [Module 10] Answer Generation
                                             │
                                             ▼
                                       [Module 11] Answer Validation (NLI + Deterministic)
                                             │
                                             ▼
                                       [Module 12] Cache Admission
```

---

## 2. Master Implementation Status (Phase-by-Phase)

- [x] **Phase 1: Foundation (COMPLETED)**
  - [x] Modular Monolith backend architecture (FastAPI, Pydantic v2, SQLAlchemy).
  - [x] Complete database schema (14 tables: users, tenants, requests, cache_entries, verification_logs, etc.).
  - [x] Module 1: High-performance ASGI Gateway (Request IDs, rate limiting, structured logging).
  - [x] Module 2: Privacy Gate (PII detection & redaction for emails, phone numbers, API keys, cards; strict tenant isolation).
  - [x] Module 3: Query Processor (text cleaning, diacritic normalization, intent classification, entity & numerical extraction).
  - [x] Embedding Service (384-dimensional unit-normalized vector embeddings with cosine similarity calculation).
  - [x] Automated test suite (13/13 passing tests).
  - [x] Frontend foundation (React 18 + TypeScript + Vite + Tailwind CSS dark SaaS UI).

- [x] **Phase 2: Semantic Caching Engine (COMPLETED)**
  - [x] Vector Database integration (ChromaDB persistent client + disk-backed persistent fallback).
  - [x] Module 4: Semantic Cache Engine (Top-k nearest neighbor retrieval, cosine similarity calculation).
  - [x] Multi-tier threshold classification: Strong (0.95+), Potential (0.85-0.94), Weak (0.70-0.84), Miss (<0.70).
  - [x] Duplicate detection & in-place cache updates during admission.
  - [x] Cache management REST APIs (`GET /api/v1/cache`, `GET /api/v1/cache/{id}`, `POST /api/v1/cache`, `DELETE /api/v1/cache/{id}`).
  - [x] Integrated Query Pipeline with live cache hit/miss routing and access frequency tracking.
  - [x] Frontend Semantic Cache Explorer (Search, seed entries, inspection, delete/invalidation).
  - [x] Automated test suite expanded (18/18 passing tests).

- [ ] **Phase 3: Intelligent Trust System & Wrong Cache Hit Detection (Next Phase)**
- [ ] **Phase 4: AI Execution, RAG & Answer Validation**
- [ ] **Phase 5: Advanced Infrastructure (Security, Freshness & Eviction)**
- [ ] **Phase 6: Frontend & Analytics Dashboard**
- [ ] **Phase 7: Testing, Benchmarking & Packaging**

---

## 3. Quickstart Guide

### Backend Setup
```bash
# 1. Activate Python virtual environment
.venv\Scripts\activate   # Windows

# 2. Run backend test suite
$env:PYTHONPATH="backend"
pytest backend/tests -v

# 3. Start FastAPI server
uvicorn app.main:app --app-dir backend --reload --port 8000
```
Swagger UI docs will be available at: `http://localhost:8000/api/v1/docs`

### Frontend Setup
```bash
cd frontend
npm run dev
```
UI will be running at: `http://localhost:5173`
