# AI Research Analyst

A local AI research assistant that ingests PDFs, performs multi-query semantic retrieval, generates grounded answers with Ollama, and evaluates answer support using retrieved evidence. An end-to-end local RAG application for research-style document analysis.

## What It Does

- Uploads PDF documents and ingests them into a local vector store
- Splits documents into chunks and creates semantic embeddings
- Expands each user question into multiple retrieval queries
- Retrieves grounded evidence from the document corpus
- Generates answers locally with Ollama
- Runs a second-pass grounding check on the answer
- Displays sources, retrieval queries, and evaluation details in the UI

## Stack

- Frontend: Next.js, React, TypeScript, Tailwind CSS
- Backend: FastAPI, Python
- Retrieval: ChromaDB, sentence-transformers embeddings
- Generation: Ollama with `llama3.1:8b`
- Orchestration: LangChain

## Current Architecture

1. PDF upload through the frontend
2. FastAPI saves PDFs and rebuilds the local Chroma collection
3. User question is expanded into multiple retrieval-friendly queries
4. Top chunks are retrieved and deduplicated
5. Ollama generates an answer using only retrieved context
6. A grounding evaluator checks whether the answer is supported

## Resume-Relevant Concepts Demonstrated

- Retrieval-Augmented Generation (RAG)
- Semantic search and vector retrieval
- Local LLM inference
- Document ingestion pipelines
- Citation-grounded answering
- Answer evaluation and hallucination reduction
- Full-stack AI application development

## Next Improvements

- Persistent chat history
- Hybrid retrieval with keyword + vector search
- Separate planner / retriever / critic agents
- Better PDF metadata filters
- Deployment and demo packaging
