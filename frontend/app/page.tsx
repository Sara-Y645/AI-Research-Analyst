"use client";

import { ChangeEvent, FormEvent, useState } from "react";

type Source = {
  source_number: number;
  source_label: string;
  file: string;
  page: number | string;
  content_preview: string;
};

type Evaluation = {
  verdict: string;
  confidence: number | null;
  rationale: string;
  supported_sources: string[];
  missing_info: string;
};

type AskResponse = {
  question: string;
  answer: string;
  retrieval_queries: string[];
  evaluation: Evaluation;
  sources: Source[];
};

type HistoryItem = {
  id: string;
  question: string;
  answer: string;
  verdict: string;
};

export default function Home() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadMessage, setUploadMessage] = useState("");
  const [question, setQuestion] = useState("");
  const [response, setResponse] = useState<AskResponse | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loadingUpload, setLoadingUpload] = useState(false);
  const [loadingAsk, setLoadingAsk] = useState(false);
  const [error, setError] = useState("");

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] ?? null;
    setSelectedFile(file);
  };

  const handleUpload = async (event: FormEvent) => {
    event.preventDefault();

    if (!selectedFile) {
      setError("Please choose a PDF file first.");
      return;
    }

    setLoadingUpload(true);
    setError("");
    setUploadMessage("");

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);

      const res = await fetch("http://127.0.0.1:8000/upload", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        throw new Error("Upload failed");
      }

      const data = await res.json();
      setUploadMessage(
        `Uploaded ${data.filename}. ${data.ingest_result.message}. Pages: ${data.ingest_result.pages_loaded}, Chunks: ${data.ingest_result.chunks_created}`
      );
    } catch {
      setError("Could not upload PDF.");
    } finally {
      setLoadingUpload(false);
    }
  };

  const handleAsk = async (event: FormEvent) => {
    event.preventDefault();

    if (!question.trim()) {
      setError("Please enter a question.");
      return;
    }

    setLoadingAsk(true);
    setError("");

    try {
      const res = await fetch("http://127.0.0.1:8000/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question }),
      });

      if (!res.ok) {
        throw new Error("Question request failed");
      }

      const data: AskResponse = await res.json();
      setResponse(data);
      setHistory((current) => [
        {
          id: `${Date.now()}`,
          question: data.question,
          answer: data.answer,
          verdict: data.evaluation.verdict,
        },
        ...current,
      ]);
    } catch {
      setError("Could not get an answer from the backend.");
    } finally {
      setLoadingAsk(false);
    }
  };

  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(245,158,11,0.16),_transparent_26%),linear-gradient(180deg,_#0c0a09,_#111827)] px-6 py-12 text-stone-100">
      <div className="mx-auto flex max-w-7xl flex-col gap-10">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="mb-3 text-sm uppercase tracking-[0.35em] text-amber-400">
              AI Research Analyst
            </p>
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
              Local Retrieval and Evidence Lab
            </h1>
            <p className="mt-4 max-w-3xl text-lg text-stone-300">
              Upload research documents, expand the user question into multiple
              retrieval queries, generate grounded answers, and score how well
              each answer is supported by evidence.
            </p>
          </div>

          <div className="rounded-2xl border border-stone-800 bg-stone-900/80 p-4 text-sm text-stone-300 backdrop-blur">
            <p className="font-semibold text-stone-100">Current pipeline</p>
            <p className="mt-1">
              PDF ingestion | Chroma retrieval | Ollama answer | grounding check
            </p>
          </div>
        </div>

        <section className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr_0.85fr]">
          <form
            onSubmit={handleUpload}
            className="rounded-3xl border border-stone-800 bg-stone-900/85 p-6 shadow-2xl shadow-black/20"
          >
            <h2 className="mb-4 text-xl font-semibold">Upload PDF</h2>
            <p className="mb-4 text-sm leading-6 text-stone-400">
              Every upload rebuilds the local vector store from the PDFs in your
              backend uploads folder.
            </p>
            <input
              type="file"
              accept=".pdf"
              onChange={handleFileChange}
              className="mb-4 block w-full text-sm text-stone-300"
            />
            <button
              type="submit"
              disabled={loadingUpload}
              className="rounded-full bg-amber-400 px-5 py-2 font-medium text-stone-950 transition hover:bg-amber-300 disabled:opacity-50"
            >
              {loadingUpload ? "Uploading..." : "Upload and Ingest"}
            </button>
            {uploadMessage ? (
              <p className="mt-4 text-sm leading-6 text-emerald-400">
                {uploadMessage}
              </p>
            ) : null}
          </form>

          <form
            onSubmit={handleAsk}
            className="rounded-3xl border border-stone-800 bg-stone-900/85 p-6 shadow-2xl shadow-black/20"
          >
            <h2 className="mb-4 text-xl font-semibold">Ask a Question</h2>
            <p className="mb-4 text-sm leading-6 text-stone-400">
              The backend now expands your question into multiple search queries
              before retrieving context.
            </p>
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="What datasets are discussed in this paper?"
              rows={5}
              className="mb-4 w-full rounded-2xl border border-stone-700 bg-stone-950 p-3 text-stone-100 outline-none placeholder:text-stone-500"
            />
            <button
              type="submit"
              disabled={loadingAsk}
              className="rounded-full bg-stone-100 px-5 py-2 font-medium text-stone-950 transition hover:bg-stone-200 disabled:opacity-50"
            >
              {loadingAsk ? "Thinking..." : "Ask"}
            </button>
          </form>

          <section className="rounded-3xl border border-stone-800 bg-stone-900/85 p-6 shadow-2xl shadow-black/20">
            <h2 className="mb-4 text-xl font-semibold">Recent Questions</h2>
            <div className="space-y-4">
              {history.length === 0 ? (
                <p className="text-sm leading-6 text-stone-400">
                  Your question history will appear here during this session.
                </p>
              ) : (
                history.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-2xl border border-stone-800 bg-stone-950 p-4"
                  >
                    <p className="text-sm font-semibold text-stone-100">
                      {item.question}
                    </p>
                    <p className="mt-2 text-xs uppercase tracking-[0.25em] text-amber-400">
                      {item.verdict}
                    </p>
                    <p className="mt-2 line-clamp-3 text-sm leading-6 text-stone-400">
                      {item.answer}
                    </p>
                  </div>
                ))
              )}
            </div>
          </section>
        </section>

        {error ? (
          <div className="rounded-2xl border border-red-900 bg-red-950/40 p-4 text-red-300">
            {error}
          </div>
        ) : null}

        {response ? (
          <section className="grid gap-6 xl:grid-cols-[1.25fr_0.95fr]">
            <div className="space-y-6">
              <div className="rounded-3xl border border-stone-800 bg-stone-900/85 p-6">
                <h2 className="mb-4 text-xl font-semibold">Answer</h2>
                <p className="whitespace-pre-wrap leading-7 text-stone-200">
                  {response.answer}
                </p>
              </div>

              <div className="rounded-3xl border border-stone-800 bg-stone-900/85 p-6">
                <h2 className="mb-4 text-xl font-semibold">Retrieval Queries</h2>
                <div className="flex flex-wrap gap-3">
                  {response.retrieval_queries.map((query) => (
                    <span
                      key={query}
                      className="rounded-full border border-stone-700 bg-stone-950 px-4 py-2 text-sm text-stone-300"
                    >
                      {query}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="space-y-6">
              <div className="rounded-3xl border border-stone-800 bg-stone-900/85 p-6">
                <h2 className="mb-4 text-xl font-semibold">Grounding Check</h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-2xl border border-stone-800 bg-stone-950 p-4">
                    <p className="text-xs uppercase tracking-[0.25em] text-stone-500">
                      Verdict
                    </p>
                    <p className="mt-2 text-lg font-semibold text-amber-400">
                      {response.evaluation.verdict}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-stone-800 bg-stone-950 p-4">
                    <p className="text-xs uppercase tracking-[0.25em] text-stone-500">
                      Confidence
                    </p>
                    <p className="mt-2 text-lg font-semibold text-stone-100">
                      {response.evaluation.confidence ?? "Unknown"}
                    </p>
                  </div>
                </div>
                <div className="mt-4 rounded-2xl border border-stone-800 bg-stone-950 p-4">
                  <p className="text-xs uppercase tracking-[0.25em] text-stone-500">
                    Rationale
                  </p>
                  <p className="mt-2 text-sm leading-6 text-stone-300">
                    {response.evaluation.rationale}
                  </p>
                </div>
                <div className="mt-4 rounded-2xl border border-stone-800 bg-stone-950 p-4">
                  <p className="text-xs uppercase tracking-[0.25em] text-stone-500">
                    Supported Sources
                  </p>
                  <p className="mt-2 text-sm leading-6 text-stone-300">
                    {response.evaluation.supported_sources.length > 0
                      ? response.evaluation.supported_sources.join(", ")
                      : "No supported sources returned."}
                  </p>
                </div>
                <div className="mt-4 rounded-2xl border border-stone-800 bg-stone-950 p-4">
                  <p className="text-xs uppercase tracking-[0.25em] text-stone-500">
                    Missing Info
                  </p>
                  <p className="mt-2 text-sm leading-6 text-stone-300">
                    {response.evaluation.missing_info}
                  </p>
                </div>
              </div>

              <div className="rounded-3xl border border-stone-800 bg-stone-900/85 p-6">
                <h2 className="mb-4 text-xl font-semibold">Sources</h2>
                <div className="space-y-4">
                  {response.sources.map((source) => (
                    <div
                      key={`${source.source_number}-${source.file}-${source.page}`}
                      className="rounded-2xl border border-stone-800 bg-stone-950 p-4"
                    >
                      <p className="text-sm font-semibold text-amber-400">
                        {source.source_label}
                      </p>
                      <p className="mt-1 text-sm text-stone-300">
                        {source.file} | Page {source.page}
                      </p>
                      <p className="mt-3 text-sm leading-6 text-stone-400">
                        {source.content_preview}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </section>
        ) : null}
      </div>
    </main>
  );
}
