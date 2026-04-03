from pathlib import Path
import os

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings


BASE_DIR = Path(__file__).resolve().parents[2]
CHROMA_DIR = BASE_DIR / "chroma_db"


def main():
    load_dotenv()

    query = input("Enter your question: ")

    embedding_model = os.getenv(
        "EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2",
    )

    vectorstore = Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=HuggingFaceEmbeddings(model_name=embedding_model),
        collection_name="research_docs",
    )

    results = vectorstore.similarity_search(query, k=3)

    print("\nTop results:\n")

    for index, doc in enumerate(results, start=1):
        print(f"Result {index}")
        print(f"Source: {doc.metadata.get('source_file', 'Unknown')}")
        print(f"Page: {doc.metadata.get('page', 'Unknown')}")
        print(doc.page_content[:500])
        print("-" * 80)


if __name__ == "__main__":
    main()
