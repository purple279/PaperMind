# PaperMind — AI-Powered Research Paper Assistant

> Explore research papers, ask evidence-grounded questions, and compare papers with source-linked citations.

PaperMind is a local-first research assistant that transforms uploaded research PDFs into searchable knowledge. It combines semantic search, keyword retrieval, and Large Language Models (LLMs) to help users explore research papers, retrieve relevant evidence, and compare findings through natural-language conversations.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [System Workflow](#system-workflow)
- [Technology Stack](#technology-stack)
- [Project Architecture](#project-architecture)
- [Installation and Setup](#installation-and-setup)
- [Screenshots](#screenshots)
- [Evaluation](#evaluation)
- [Project Status and Future Improvements](#project-status-and-future-improvements)
- [License](#license)

## Overview

Finding a specific methodology, result, or contribution across lengthy research papers can be time-consuming. Researchers often need to search through multiple documents and manually cross-reference information to understand how different studies relate to one another.

PaperMind simplifies this process by providing a centralized research library where users can upload PDFs, ask questions about individual papers, retrieve relevant passages, and compare two selected papers.

The application uses a Retrieval-Augmented Generation (RAG) pipeline to generate responses grounded in retrieved document content, with citations identifying the source paper and relevant page information.

PaperMind also supports general questions and mixed research queries, allowing users to explore both uploaded documents and broader topics.

## Features

| Feature | Description |
|---|---|
| **Research Library** | Upload, organize, and manage research papers. |
| **PDF Processing** | Extract document text and divide it into meaningful chunks with page and section metadata. |
| **Embedding Generation** | Convert document chunks and queries into vector representations using Sentence Transformers. |
| **Semantic Retrieval** | Retrieve relevant passages based on contextual similarity. |
| **Keyword Retrieval** | Use BM25 to identify passages containing relevant terms. |
| **Hybrid Retrieval** | Combine semantic and keyword search using Reciprocal Rank Fusion (RRF). |
| **Research Chat** | Ask questions about individual papers and receive evidence-grounded responses. |
| **Paper Comparison** | Compare two selected papers through a single integrated response using evidence retrieved from both documents. |
| **Source Citations** | Display source-document information, sections, and page references for retrieved evidence. |
| **Answer Verification** | Check whether cited passages support generated research answers. |
| **Retrieval Evaluation** | Calculate Precision@K, Recall@K, and Mean Reciprocal Rank (MRR). |
| **LLM Provider Fallback** | Use Gemini as the primary provider and Groq as a fallback when configured. |
| **Persistent Storage** | Store document records and conversation history using SQLite. |

> **Reranking:** A cross-encoder reranker implementation and a manual evaluation script are present in the project. However, reranking is not currently integrated into the active API retrieval workflow.

## System Workflow

PaperMind follows a Retrieval-Augmented Generation (RAG) architecture that connects document ingestion, information retrieval, and evidence-grounded response generation.

### 1. PDF Ingestion and Indexing

```mermaid
flowchart TD
    A[Upload Research Paper PDF] --> B[FastAPI Validation and File Storage]
    B --> C[PDF Text Extraction]
    C --> D[Text Cleaning and Chunking]
    D --> E[Embedding Generation]
    E --> F[(ChromaDB Vector Storage)]
    B --> G[(SQLite Document Records)]
```

Uploaded PDFs are processed to extract text and divide it into smaller chunks. Each chunk is converted into an embedding and stored in ChromaDB along with its associated metadata. Document records are maintained separately in SQLite.

### 2. Research Chat and Retrieval

```mermaid
flowchart TD
    A[User Research Query] --> B[FastAPI Chat Endpoint]
    B --> C{Query Type}

    C -->|Paper-grounded| D[Semantic Retrieval]
    C -->|Paper-grounded| E[BM25 Keyword Retrieval]

    D --> F[Reciprocal Rank Fusion]
    E --> F

    F --> G[Relevant Evidence]
    G --> H[Provider Selection]
    H --> I[Gemini Primary / Groq Fallback]
    I --> J[Answer Generation]
    J --> K[Citation Validation]
    K --> L[Evidence Verification]
    L --> M[Final Response with Citations]

    C -->|General| N[General Knowledge Generation]
    N --> H
```

For paper-grounded queries, semantic and keyword retrieval independently identify relevant passages. Reciprocal Rank Fusion combines their rankings to produce a unified evidence set.

The selected LLM provider generates a response using the available context. Citations are validated against retrieved chunks, and paper-grounded answers undergo an additional evidence-verification step.

General questions can be answered without document retrieval.

### 3. Compare Papers

```mermaid
flowchart TD
    A[Select Two Research Papers] --> B[Enter Comparison Query]

    B --> C[Hybrid Retrieval for Paper One]
    B --> D[Hybrid Retrieval for Paper Two]

    C --> E[Combine Retrieved Evidence]
    D --> E

    E --> F[Single Comparison Generation Request]
    F --> G[Citation Validation]
    G --> H[Verify Citation Coverage for Both Papers]
    H --> I[Integrated Comparison with Citations]
```

Paper comparison uses separate retrieval operations for each selected document. The retrieved evidence is combined with its source metadata and passed to a single comparison-generation request.

This produces one integrated response rather than two independent answers. The comparison workflow also checks whether citations cover both selected papers.

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| PDF Processing | PyMuPDF |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Keyword Retrieval | BM25, `rank-bm25` |
| Hybrid Retrieval | Reciprocal Rank Fusion |
| AI Providers | Google Gemini, Groq |
| Local Database | SQLite |
| Frontend | React, TypeScript, Vite |
| Response Rendering | React Markdown, remark, KaTeX |

Dependencies are maintained in [`requirements.txt`](requirements.txt) and [`frontend/package.json`](frontend/package.json).

## Project Architecture

```text
PaperMind/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── __init__.py
├── app/
│   └── __init__.py
├── data/
│   ├── processed/
│   │   └── evaluation_dataset.json
│   ├── papers/                 # Local uploaded PDFs
│   ├── chroma_db/              # Persistent vector database
│   └── papermind.db            # SQLite database
├── frontend/
│   ├── .oxlintrc.json
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── tsconfig.app.json
│   ├── tsconfig.node.json
│   ├── vite.config.ts
│   ├── public/
│   │   ├── favicon.svg
│   │   └── icons.svg
│   └── src/
│       ├── App.css
│       ├── App.tsx
│       ├── index.css
│       ├── main.tsx
│       ├── components/
│       │   ├── ChatInterface.tsx
│       │   ├── CitationCard.tsx
│       │   ├── DocumentUpload.tsx
│       │   ├── Header.tsx
│       │   ├── MarkdownAnswer.tsx
│       │   ├── Sidebar.tsx
│       │   └── ThemeToggle.tsx
│       ├── pages/
│       │   ├── ComparePapers.tsx
│       │   ├── Dashboard.tsx
│       │   ├── Library.tsx
│       │   └── ResearchChat.tsx
│       └── services/
│           └── api.ts
├── src/
│   ├── __init__.py
│   ├── storage.py
│   ├── api/
│   │   └── main.py
│   ├── chunking/
│   │   ├── __init__.py
│   │   ├── chunker.py
│   │   ├── docling_chunker.py
│   │   └── section_detector.py
│   ├── embeddings/
│   │   ├── __init__.py
│   │   └── embedder.py
│   ├── evaluation/
│   │   └── metrics.py
│   ├── generation/
│   │   ├── __init__.py
│   │   └── answer_generator.py
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── ingestion_pipeline.py
│   │   └── pdf_loader.py
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   └── text_cleaner.py
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── hybrid_retriever.py
│   │   ├── keyword_search.py
│   │   ├── reranker.py
│   │   └── retriever.py
│   └── vectorstore/
│       ├── __init__.py
│       └── chroma_store.py
└── tests/
    ├── __init__.py
    ├── inspect_evaluation_chunks.py
    ├── test_answer_generation.py
    ├── test_chunker.py
    ├── test_embedding.py
    ├── test_evaluation_dataset.py
    ├── test_evaluation_metrics.py
    ├── test_groq.py
    ├── test_hybrid_retriever.py
    ├── test_ingestion_pipeline.py
    ├── test_keyword_search.py
    ├── test_pdf_loader.py
    ├── test_reranker.py
    ├── test_retrieval_evaluation.py
    ├── test_retriever.py
    ├── test_section_detector.py
    ├── test_text_cleaner.py
    └── test_vectorstore.py
```

### Key Modules

| Module | Responsibility |
|---|---|
| `src/api/main.py` | FastAPI endpoints for document uploads, document management, chat, conversations, and paper comparison. |
| `src/ingestion/` | PDF extraction and document ingestion. |
| `src/chunking/` | Text chunking and section detection. |
| `src/embeddings/embedder.py` | Generates embeddings for document chunks and user queries. |
| `src/retrieval/` | Implements semantic, BM25 keyword, and hybrid retrieval. |
| `src/generation/answer_generator.py` | Handles LLM provider selection, response generation, citations, and evidence verification. |
| `src/vectorstore/chroma_store.py` | Manages persistent ChromaDB storage and retrieval operations. |
| `src/storage.py` | Manages SQLite document records and conversation history. |
| `src/evaluation/metrics.py` | Implements retrieval evaluation metrics. |
| `frontend/src/` | Contains the React application, pages, reusable components, and API integration. |

### Local Data Storage

The `data/` directory contains application data rather than source code.

- `data/papers/` — uploaded research PDFs.
- `data/chroma_db/` — persistent vector embeddings and associated document data.
- `data/papermind.db` — SQLite document records and conversation history.
- `data/processed/evaluation_dataset.json` — labeled data used for retrieval evaluation.

These files are intended for local runtime use and should not be published as part of the application source.

## Installation and Setup

### Prerequisites

- Python 3.10 or newer (Python 3.11 recommended).
- Node.js `^20.19.0` or `>=22.12.0`.
- npm.
- At least one configured Gemini or Groq API key for AI-generated responses.

### 1. Clone the Repository

```bash
git clone <repository-url>
cd PaperMind
```

### 2. Set Up the Backend

Create a Python virtual environment:

```powershell
py -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a local `.env` file from the provided template:

```powershell
Copy-Item .env.example .env
```

Add your API credentials to `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
```

Gemini is used as the primary provider, with Groq as a fallback when configured.

You need at least one valid provider key for AI-generated responses.

**Security:** Never commit `.env` or expose API credentials in source code.

### 4. Set Up the Frontend

Open a second terminal:

```powershell
cd frontend
npm ci
```

### 5. Start the Backend

From the project root, with the virtual environment activated:

```powershell
python -m uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

### 6. Start the Frontend

From the `frontend/` directory:

```powershell
npm run dev
```

Open the local URL displayed by Vite, normally:

`http://localhost:5173`

The frontend uses `http://localhost:8000` as its default backend URL. The optional `VITE_API_URL` variable can override this URL through the Vite environment.

On first use, upload a research PDF through the Dashboard. PaperMind will process and index the document for retrieval.

## Screenshots

Application screenshots will be added to showcase the main PaperMind interfaces.

| Interface | Description |
|---|---|
| **Dashboard** | Overview and research paper upload. |
| **Research Library** | Manage uploaded research documents. |
| **Research Chat** | Ask questions and explore evidence from papers. |
| **Compare Papers** | Generate integrated comparisons between two research papers. |

## Evaluation

PaperMind includes retrieval evaluation utilities in `src/evaluation/metrics.py`.

The implemented metrics include:

- **Precision@K** — measures the proportion of relevant results among the top K retrieved passages.
- **Recall@K** — measures how many of the labeled relevant passages are retrieved within the top K results.
- **Mean Reciprocal Rank (MRR)** — measures the ranking position of the first relevant result.

The manual retrieval evaluation script, `tests/test_retrieval_evaluation.py`, uses the evaluation dataset and local ChromaDB collection to evaluate semantic, keyword, and hybrid retrieval.

Run the evaluation from the project root after preparing the required local collection and dataset:

```powershell
python tests\test_retrieval_evaluation.py
```

**Evaluation scope:** These metrics evaluate retrieval quality. They do not independently measure generated-answer accuracy, citation faithfulness, or overall application performance.

The project contains both automated tests and manual diagnostic scripts; not every file named `test_*.py` is a pytest test.

## Project Status and Future Improvements

PaperMind currently supports:

- Local research PDF ingestion and indexing.
- Semantic and keyword-based retrieval.
- Hybrid retrieval using Reciprocal Rank Fusion.
- Evidence-grounded research conversations.
- Source-linked citations and answer verification.
- Two-paper comparison.
- Persistent document and conversation storage.
- Retrieval evaluation metrics.

AI-generated responses require a configured external LLM provider. Document storage and retrieval data remain local; model inference is not performed locally.

Potential future improvements include:

- Integrating cross-encoder reranking into the active retrieval pipeline.
- Expanding automated retrieval and answer-quality evaluation.
- Improving research-paper summarization.
- Adding benchmark results and application screenshots.
- Exploring additional research-oriented AI capabilities.

## Author

**Vashundthera**

- GitHub: [purple279](https://github.com/purple279)
- LinkedIn: [vashundthera7](https://www.linkedin.com/in/vashundthera7/)

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
