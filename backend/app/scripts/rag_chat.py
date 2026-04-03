from pathlib import Path
import os

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import ChatOllama


BASE_DIR = Path(__file__).resolve().parents[2]
CHROMA_DIR = BASE_DIR / "chroma_db"


def format_context(documents):
    context_parts = []

    for index, doc in enumerate(documents, start=1):
        source = doc.metadata.get("source_file", "Unknown")
        page = doc.metadata.get("page", "Unknown")

        context_parts.append(
            f"[Source {index} | File: {source} | Page: {page}]\n{doc.page_content}"
        )

    return "\n\n".join(context_parts)


def main():
    load_dotenv()

    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    embedding_model = os.getenv(
        "EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2",
    )

    question = input("Ask a question about your document: ")

    vectorstore = Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=HuggingFaceEmbeddings(model_name=embedding_model),
        collection_name="research_docs",
    )

    retrieved_docs = vectorstore.similarity_search(question, k=4)
    context = format_context(retrieved_docs)

    llm = ChatOllama(
        model=ollama_model,
        base_url=ollama_base_url,
        temperature=0.2,
    )

    prompt = f"""
You are an AI research analyst.

Answer the user's question using only the provided context.
If the answer is not supported by the context, say:
"I could not find enough evidence in the retrieved documents."

Be precise, clear, and concise.
At the end, add a section called "Sources Used" and list the source numbers you relied on.

User Question:
{question}

Retrieved Context:
{context}
"""

    response = llm.invoke(prompt)

    print("\nAnswer:\n")
    print(response.content)

    print("\nRetrieved Sources:\n")
    for index, doc in enumerate(retrieved_docs, start=1):
        print(
            f"{index}. File: {doc.metadata.get('source_file', 'Unknown')} | "
            f"Page: {doc.metadata.get('page', 'Unknown')}"
        )


if __name__ == "__main__":
    main()
