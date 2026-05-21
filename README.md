# Hybrid RAG Enterprise AI Platform

A production-oriented Hybrid RAG SaaS foundation with a FastAPI backend, React frontend, PostgreSQL-ready persistence, PDF ingestion, hybrid retrieval, streaming chat, source citations, and Dockerized infrastructure.

## Quick Start

1. Copy environment files:
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```
2. Start services:
   ```bash
   docker compose up --build
   ```
3. Open the app:
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000/docs

The backend falls back to deterministic local embeddings and SQLite when external services are not configured, while keeping the same interfaces for OpenAI, PostgreSQL, ChromaDB, reranking, and production deployment.

## Architecture

- `frontend/` - React, Tailwind, TanStack Query, Zustand, streaming chat UI
- `backend/` - FastAPI, SQLAlchemy async, JWT auth, upload/search/chat APIs
- `backend/app/rag/` - PDF parsing, chunking, embeddings, BM25/vector fusion, reranking, prompting
- `uploads/` - durable PDF storage
- `vector-store/` - ChromaDB persistent vector store
- `docker/` - backend/frontend container files
- `nginx/` - reverse proxy config
- `tests/` - smoke and integration test location

## Core Capabilities

- Multi-PDF upload with validation and async ingestion
- Collections/workspaces with per-user isolation
- Persistent documents, chunks, chats, messages, and notifications
- Hybrid retrieval: BM25, vector search, RRF fusion, query rewriting, query expansion, MMR, metadata filters, context compression, and optional cross-encoder reranking
- Streaming LLM responses with source citations and page references
- Semantic search with highlighted evidence and confidence scoring
- Enterprise UI: dashboard, chat, upload workspace, search, analytics, profile, dark/light mode

