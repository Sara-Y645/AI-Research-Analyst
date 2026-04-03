from pathlib import Path
import os
import shutil

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


BASE_DIR = Path(__file__).resolve().parents[2]
UPLOADS_DIR = BASE_DIR / "uploads"
CHROMA_DIR = BASE_DIR / "chroma_db"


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
        chunk_size=1000,
        chunk_overlap=200,
    )
    return splitter.split_documents(documents)


def main():
    load_dotenv()

    if CHROMA_DIR.exists():
        shutil.rmtree(CHROMA_DIR)

    documents = load_pdf_documents()

    if not documents:
        print("No PDF files found in uploads/")
        return

    chunks = chunk_documents(documents)

    embedding_model = os.getenv(
        "EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2",
    )

    embeddings = HuggingFaceEmbeddings(model_name=embedding_model)

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(CHROMA_DIR),
        collection_name="research_docs",
    )

    print(f"Loaded {len(documents)} pages")
    print(f"Created {len(chunks)} chunks")
    print("Chroma DB created successfully")
    print(vectorstore._collection.count())


if __name__ == "__main__":
    main()
