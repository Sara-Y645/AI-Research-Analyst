from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.services.rag_service import UPLOADS_DIR, ask_question, ingest_documents


app = FastAPI(title="AI Research Analyst Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "Backend is running"}


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    file_path = Path(UPLOADS_DIR) / file.filename

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    ingest_result = ingest_documents()

    return {
        "filename": file.filename,
        "ingest_result": ingest_result,
    }


@app.post("/ask")
async def ask(request: dict):
    question = request.get("question", "").strip()

    if not question:
        raise HTTPException(status_code=400, detail="Question is required")

    return ask_question(question)
