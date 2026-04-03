from pathlib import Path
from functools import lru_cache
import hashlib
import os
import re
import shutil

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import ChatOllama
from langchain_text_splitters import RecursiveCharacterTextSplitter


BASE_DIR = Path(__file__).resolve().parents[2]
UPLOADS_DIR = BASE_DIR / "uploads"
CHROMA_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "research_docs"

load_dotenv()


@lru_cache(maxsize=1)
def get_embedding_model():
    model_name = os.getenv(
        "EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2",
    )
    return HuggingFaceEmbeddings(
        model=model_name,
        model_kwargs={"local_files_only": True},
    )


@lru_cache(maxsize=1)
def get_llm():
    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        temperature=0.1,
    )


def get_vectorstore():
    return Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=get_embedding_model(),
        collection_name=COLLECTION_NAME,
    )


def load_pdf_documents():
    documents = []

    for pdf_file in UPLOADS_DIR.glob("*.pdf"):
        loader = PyPDFLoader(str(pdf_file))
        docs = loader.load()

        for doc in docs:
            doc.metadata["source_file"] = pdf_file.name

        documents.extend(docs)

    return documents


def chunk_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
    )
    return splitter.split_documents(documents)


def ingest_documents():
    documents = load_pdf_documents()

    if not documents:
        return {
            "pages_loaded": 0,
            "chunks_created": 0,
            "message": "No PDF files found in uploads/",
        }

    if CHROMA_DIR.exists():
        shutil.rmtree(CHROMA_DIR)

    chunks = chunk_documents(documents)

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=get_embedding_model(),
        persist_directory=str(CHROMA_DIR),
        collection_name=COLLECTION_NAME,
    )

    return {
        "pages_loaded": len(documents),
        "chunks_created": len(chunks),
        "stored_chunks": vectorstore._collection.count(),
        "message": "Documents ingested successfully",
    }


def format_context(documents):
    context_parts = []

    for index, doc in enumerate(documents, start=1):
        source = doc.metadata.get("source_file", "Unknown")
        page = doc.metadata.get("page", "Unknown")
        content = doc.page_content.strip()

        context_parts.append(
            f"[SOURCE_{index}]\n"
            f"File: {source}\n"
            f"Page: {page}\n"
            f"Content:\n{content}"
        )

    return "\n\n".join(context_parts)


def extract_text(response):
    content = response.content
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                text_parts.append(item["text"])
            else:
                text_parts.append(str(item))
        return "\n".join(text_parts).strip()

    return str(content).strip()


def unique_documents(documents):
    seen = set()
    unique_docs = []

    for doc in documents:
        source = doc.metadata.get("source_file", "Unknown")
        page = doc.metadata.get("page", "Unknown")
        fingerprint = hashlib.md5(
            f"{source}|{page}|{doc.page_content}".encode("utf-8")
        ).hexdigest()

        if fingerprint in seen:
            continue

        seen.add(fingerprint)
        unique_docs.append(doc)

    return unique_docs


def generate_query_expansions(question):
    prompt = f"""
You are helping with document retrieval.

Generate 3 alternative search queries for the user question below.
Keep them short and retrieval-friendly.
Each query should focus on a different wording or aspect of the same intent.

Return only the queries, one per line, with no numbering.

Question:
{question}
"""

    response = get_llm().invoke(prompt)
    lines = [line.strip("- ").strip() for line in extract_text(response).splitlines()]
    cleaned = [line for line in lines if line]

    queries = [question]
    for line in cleaned:
        if line not in queries:
            queries.append(line)

    return queries[:4]


def retrieve_documents(question, k_per_query=3, max_documents=4):
    vectorstore = get_vectorstore()
    queries = generate_query_expansions(question)

    candidate_docs = []
    for query in queries:
        results = vectorstore.similarity_search(query, k=k_per_query)
        candidate_docs.extend(results)

    deduped = unique_documents(candidate_docs)
    return queries, deduped[:max_documents]


def generate_answer(question, retrieved_docs):
    context = format_context(retrieved_docs)

    prompt = f"""
You are an AI research analyst.

Use only the retrieved context below.
Do not make up facts.
If the answer is not supported by the context, say:
"I could not find enough evidence in the retrieved documents."

Rules:
- Give a direct answer first.
- Then add a short section called "Evidence".
- In the Evidence section, cite sources only using these labels: SOURCE_1, SOURCE_2, SOURCE_3, SOURCE_4
- Do not invent any source labels.
- Only cite a source if it actually supports the statement.

Question:
{question}

Retrieved Context:
{context}
"""

    response = get_llm().invoke(prompt)
    return extract_text(response)


def parse_evaluation(text):
    verdict_match = re.search(r"VERDICT:\s*(.+)", text)
    confidence_match = re.search(r"CONFIDENCE:\s*(.+)", text)
    rationale_match = re.search(r"RATIONALE:\s*(.+)", text)
    supported_match = re.search(r"SUPPORTED_SOURCES:\s*(.+)", text)
    missing_match = re.search(r"MISSING_INFO:\s*(.+)", text)

    confidence_value = confidence_match.group(1).strip() if confidence_match else "unknown"
    try:
        confidence_value = int(re.findall(r"\d+", confidence_value)[0])
    except (IndexError, ValueError, TypeError):
        confidence_value = None

    return {
        "verdict": verdict_match.group(1).strip() if verdict_match else "unknown",
        "confidence": confidence_value,
        "rationale": rationale_match.group(1).strip() if rationale_match else "No rationale returned.",
        "supported_sources": (
            [item.strip() for item in supported_match.group(1).split(",") if item.strip()]
            if supported_match
            else []
        ),
        "missing_info": missing_match.group(1).strip() if missing_match else "None noted.",
    }


def evaluate_answer(question, answer, retrieved_docs):
    context = format_context(retrieved_docs)

    prompt = f"""
You are validating whether an answer is grounded in retrieved evidence.

Evaluate the answer using only the retrieved context.

Return exactly these 5 lines:
VERDICT: grounded | partially_grounded | not_grounded
CONFIDENCE: number from 0 to 100
RATIONALE: one short paragraph
SUPPORTED_SOURCES: comma-separated source labels like SOURCE_1, SOURCE_3
MISSING_INFO: one short sentence

Question:
{question}

Answer:
{answer}

Retrieved Context:
{context}
"""

    response = get_llm().invoke(prompt)
    return parse_evaluation(extract_text(response))


def ask_question(question: str):
    retrieval_queries, retrieved_docs = retrieve_documents(question)
    answer = generate_answer(question, retrieved_docs)
    evaluation = evaluate_answer(question, answer, retrieved_docs)

    sources = []
    for index, doc in enumerate(retrieved_docs, start=1):
        sources.append(
            {
                "source_number": index,
                "source_label": f"SOURCE_{index}",
                "file": doc.metadata.get("source_file", "Unknown"),
                "page": doc.metadata.get("page", "Unknown"),
                "content_preview": doc.page_content[:300],
            }
        )

    return {
        "question": question,
        "answer": answer,
        "retrieval_queries": retrieval_queries,
        "evaluation": evaluation,
        "sources": sources,
    }
