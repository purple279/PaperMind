
from pathlib import Path
import re
import logging
import os
import traceback
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.chunking.chunker import chunk_pdf
from src.embeddings.embedder import Embedder
from src.vectorstore.chroma_store import ChromaStore

from src.retrieval.retriever import Retriever
from src.retrieval.keyword_search import KeywordRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.generation.answer_generator import AnswerGenerator
from src.storage import AppStorage


logger = logging.getLogger("uvicorn.error")


def _redact_sensitive_values(text: str) -> str:
    for name, value in os.environ.items():
        if value and re.search(
            r"(?:API_KEY|ACCESS_KEY|PRIVATE_KEY|SECRET|TOKEN|PASSWORD|CREDENTIAL)",
            name,
            re.IGNORECASE,
        ):
            text = text.replace(value, "[REDACTED]")

    text = re.sub(
        r"(?i)(authorization\s*[:=]\s*(?:bearer\s+)?|bearer\s+)[^\s,;\"']+",
        r"\1[REDACTED]",
        text,
    )
    return re.sub(
        r"\b(?:gsk_[A-Za-z0-9_-]+|AIza[A-Za-z0-9_-]+|sk-[A-Za-z0-9_-]+)\b",
        "[REDACTED]",
        text,
    )


# --------------------------------------------------
# Application setup
# --------------------------------------------------

app = FastAPI(
    title="Research Paper Intelligence API",
    description="AI-powered research paper analysis system",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PAPER_DIRECTORY = Path("data/papers")
PAPER_DIRECTORY.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 25 * 1024 * 1024
storage = AppStorage()


# --------------------------------------------------
# Initialize reusable components
# --------------------------------------------------

embedder = None
vector_store = None
answer_generator = None


def get_components():
    global embedder, vector_store

    if embedder is None:
        embedder = Embedder()

    if vector_store is None:
        vector_store = ChromaStore()

    return embedder, vector_store


def get_answer_generator():
    global answer_generator

    if answer_generator is None:
        answer_generator = AnswerGenerator()

    return answer_generator


# --------------------------------------------------
# Health check
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Research Paper Intelligence API is running",
        "status": "healthy"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.on_event("startup")
def synchronize_existing_documents():
    _, store = get_components()
    stored = store.collection.get(include=["metadatas"])
    counts = {}
    for metadata in stored.get("metadatas", []):
        if metadata:
            name = metadata.get("document_name")
            if name:
                counts[name] = counts.get(name, 0) + 1

    known_names = {row["document_name"] for row in storage.list_documents()}
    for pdf_path in sorted(PAPER_DIRECTORY.glob("*.pdf")):
        document_name = pdf_path.stem
        if document_name in known_names:
            continue
        suffix = document_name.rsplit("_", 1)[-1]
        document_id = suffix if re.fullmatch(r"[0-9a-f]{8}", suffix) else uuid4().hex[:8]
        display_name = document_name[:-(len(suffix) + 1)] if re.fullmatch(r"[0-9a-f]{8}", suffix) else document_name
        storage.upsert_document(
            document_id=document_id,
            document_name=document_name,
            display_name=display_name,
            chunk_count=counts.get(document_name, 0),
            pdf_path=pdf_path,
        )


@app.get("/documents")
def list_documents():
    rows = storage.list_documents()
    existing = []
    for row in rows:
        if Path(row["pdf_path"]).is_file():
            existing.append({
                "document_id": row["document_id"],
                "document_name": row["document_name"],
                "display_name": row["display_name"],
                "chunks": row["chunk_count"],
            })
    return {"documents": existing}


# --------------------------------------------------
# PDF upload and processing
# --------------------------------------------------

@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 25 MB limit."
        )

    document_id = uuid4().hex[:8]
    original_name = Path(file.filename).stem
    document_name = f"{original_name}_{document_id}"

    pdf_path = PAPER_DIRECTORY / f"{document_name}.pdf"

    try:
        pdf_path.write_bytes(content)

        chunks = chunk_pdf(
            pdf_path=pdf_path,
            document_name=document_name
        )

        if not chunks:
            raise ValueError(
                "No text chunks could be extracted from this PDF."
            )

        model, store = get_components()

        texts = [
            chunk["contextualized_text"]
            for chunk in chunks
        ]

        embeddings = model.generate_embeddings(texts)

        total_chunks = store.add_chunks(
            chunks=chunks,
            embeddings=embeddings
        )

        storage.upsert_document(
            document_id=document_id,
            document_name=document_name,
            display_name=original_name,
            chunk_count=len(chunks),
            pdf_path=pdf_path,
        )

        return {
            "message": "Research paper uploaded successfully.",
            "document_id": document_id,
            "document_name": document_name,
            "total_chunks_created": len(chunks),
            "total_chunks_in_database": total_chunks
        }

    except Exception:
        if pdf_path.exists():
            pdf_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="Document processing failed. Please try again."
        )

    finally:
        await file.close()


# --------------------------------------------------
# Retrieve uploaded PDF
# --------------------------------------------------

@app.get("/documents/{document_name}/pdf")
def get_document_pdf(document_name: str):

    if Path(document_name).name != document_name:
        raise HTTPException(
            status_code=400,
            detail="Invalid document name."
        )

    pdf_path = PAPER_DIRECTORY / f"{document_name}.pdf"

    if not pdf_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"{document_name}.pdf"
    )


@app.delete("/documents/{document_name}")
def delete_document(document_name: str):
    if Path(document_name).name != document_name:
        raise HTTPException(status_code=400, detail="Invalid document name.")

    document = storage.get_document_by_name(document_name)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    pdf_path = Path(document["pdf_path"])
    try:
        _, store = get_components()
        store.delete_document(document_name)
        if pdf_path.is_file():
            pdf_path.unlink()
        storage.delete_document(document_name)
    except Exception:
        logger.error(
            "Document deletion failed for %s:\n%s",
            document_name,
            _redact_sensitive_values(traceback.format_exc()),
        )
        raise HTTPException(
            status_code=500,
            detail="The paper could not be deleted completely.",
        )

    return {
        "message": "Paper deleted successfully.",
        "document_name": document_name,
    }


# --------------------------------------------------
# Chat request model
# --------------------------------------------------

class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_name: str | None = None
    conversation_id: str | None = None


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=200)
    selected_document: str | None = None


class ComparisonRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    first_document_name: str = Field(min_length=1)
    second_document_name: str = Field(min_length=1)


@app.post("/conversations")
def create_conversation(request: ConversationCreateRequest):
    conversation_id = storage.create_conversation(
        title=request.title,
        selected_document=request.selected_document,
    )
    conversation = storage.get_conversation(conversation_id)
    return conversation


@app.get("/conversations")
def list_conversations():
    return {"conversations": storage.list_conversations()}


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    conversation = storage.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@app.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    if not storage.get_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    storage.delete_conversation(conversation_id)
    return {"message": "Conversation deleted."}


def persist_assistant_message(conversation_id, answer, citations, verification):
    storage.add_message(
        conversation_id,
        "assistant",
        answer,
        citations=citations,
        verification=verification,
    )


# --------------------------------------------------
# Chat endpoint
# --------------------------------------------------


@app.post("/chat/ask")
def ask_question(request: QuestionRequest):

    try:
        generator = get_answer_generator()
        conversation_id = request.conversation_id
        if conversation_id:
            if not storage.get_conversation(conversation_id):
                conversation_id = None
        if not conversation_id:
            conversation_id = storage.create_conversation(
                title=request.question[:80],
                selected_document=request.document_name,
            )

        conversation = storage.get_conversation(conversation_id)
        history = conversation["messages"][-10:] if conversation else []
        new_title = None
        if conversation and conversation["title"] in {"New conversation", ""}:
            new_title = request.question[:80]
        storage.touch_conversation(
            conversation_id,
            title=new_title,
            selected_document=request.document_name,
        )
        storage.add_message(conversation_id, "user", request.question)

        # 1. Understand what the user is asking.
        intent = generator.classify_question(request.question)

        category = intent["category"]
        scope = intent["scope"]
        normalized_question = request.question.lower()
        followup_references = (
            " it ",
            " its ",
            " they ",
            " them ",
            " this ",
            " that ",
        )
        padded_question = f" {normalized_question.strip()} "
        if (
            request.document_name
            and history
            and any(reference in padded_question for reference in followup_references)
        ):
            category = "paper"
            if any(term in normalized_question for term in (
                "methodology",
                "limitations",
                "results",
                "contributions",
                "findings",
            )):
                scope = "specific"

        # 2. General questions: answer using general AI knowledge.
        if category == "general":

            response = generator.generate_general_response(
                request.question,
                conversation_history=history,
            )
            verification = {
                "status": "general_knowledge",
                "reason": "Answered using general AI knowledge."
            }
            persist_assistant_message(
                conversation_id,
                response,
                [],
                verification,
            )

            return {
                "question": request.question,
                "answer": response,
                "citations": [],
                "verification": verification,
                "conversation_id": conversation_id,
            }

        # 3. Initialize retrieval for paper-related questions.
        model, store = get_components()

        semantic_retriever = Retriever(store, model)
        keyword_retriever = KeywordRetriever(store)

        hybrid_retriever = HybridRetriever(
            semantic_retriever,
            keyword_retriever
        )

        # 4. Broad paper questions need evidence from multiple sections.
        if scope == "overview":

            overview_queries = [
                request.question,
                "research problem motivation objectives and main contributions",
                "abstract introduction proposed methodology approach",
                "experiments datasets evaluation results findings",
                "discussion limitations conclusion and future work"
            ]

            retrieved_chunks = []
            seen_chunk_ids = set()

            for query in overview_queries:

                chunks = hybrid_retriever.retrieve(
                    query=query,
                    top_k=4,
                    candidate_k=20,
                    document_name=request.document_name
                )

                for chunk in chunks:

                    chunk_id = chunk["chunk_id"]

                    if chunk_id not in seen_chunk_ids:
                        seen_chunk_ids.add(chunk_id)
                        retrieved_chunks.append(chunk)

            retrieved_chunks = retrieved_chunks[:15]

        else:

            # Specific paper and hybrid questions.
            retrieved_chunks = hybrid_retriever.retrieve(
                query=request.question,
                top_k=5,
                candidate_k=20,
                document_name=request.document_name
            )

        # 5. Paper-specific questions must remain evidence-grounded.
        if category == "paper":

            if not retrieved_chunks:
                verification = {
                    "status": "not_verifiable",
                    "reason": "No relevant paper passages were retrieved."
                }
                answer = (
                    "I couldn't find enough relevant information "
                    "in the uploaded papers to answer this question. "
                    "Please check that the correct paper is selected "
                    "or try asking about a specific section."
                )
                persist_assistant_message(conversation_id, answer, [], verification)
                return {
                    "question": request.question,
                    "answer": answer,
                    "citations": [],
                    "verification": verification,
                    "conversation_id": conversation_id,
                }

            result = generator.generate_answer(
                question=request.question,
                retrieved_chunks=retrieved_chunks,
                conversation_history=history,
            )

            verification = generator.verify_answer(
                answer=result["answer"],
                citations=result["citations"],
                retrieved_chunks=retrieved_chunks
            )
            persist_assistant_message(
                conversation_id,
                result["answer"],
                result["citations"],
                verification,
            )

            return {
                "question": request.question,
                "answer": result["answer"],
                "citations": result["citations"],
                "verification": verification,
                "conversation_id": conversation_id,
            }

        # 6. Hybrid questions: combine paper evidence and general knowledge.
        if category == "hybrid":

            result = generator.generate_hybrid_answer(
                question=request.question,
                retrieved_chunks=retrieved_chunks,
                conversation_history=history,
            )

            if result["paper_answer"] and result["citations"]:

                verification = generator.verify_answer(
                    answer=result["paper_answer"],
                    citations=result["citations"],
                    retrieved_chunks=retrieved_chunks
                )

            else:

                verification = {
                    "status": "partial",
                    "reason": (
                        "The general explanation is available, "
                        "but no relevant paper evidence was retrieved."
                    )
                }
            persist_assistant_message(
                conversation_id,
                result["answer"],
                result["citations"],
                verification,
            )

            return {
                "question": request.question,
                "answer": result["answer"],
                "citations": result["citations"],
                "verification": verification,
                "conversation_id": conversation_id,
            }

        raise ValueError("Unsupported question category.")

    except Exception:
        logger.error(
            "Unhandled exception while processing POST /chat/ask:\n%s",
            _redact_sensitive_values(traceback.format_exc()),
        )

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing your message. Please try again."
        )


@app.post("/papers/compare")
def compare_papers(request: ComparisonRequest):
    if request.first_document_name == request.second_document_name:
        raise HTTPException(
            status_code=400,
            detail="Select two different papers to compare.",
        )

    try:
        model, store = get_components()
        semantic_retriever = Retriever(store, model)
        keyword_retriever = KeywordRetriever(store)
        hybrid_retriever = HybridRetriever(
            semantic_retriever,
            keyword_retriever,
        )

        queries = [
            request.question,
            "main contributions and research objectives",
            "methodology experiments and findings",
        ]
        retrieved_chunks = []
        seen_ids = set()
        chunks_by_document = {}
        for document_name in (
            request.first_document_name,
            request.second_document_name,
        ):
            document_chunks = []
            for query in queries:
                chunks = hybrid_retriever.retrieve(
                    query=query,
                    top_k=3,
                    candidate_k=10,
                    document_name=document_name,
                )
                for chunk in chunks:
                    if (
                        chunk["chunk_id"] not in seen_ids
                        and len(document_chunks) < 4
                    ):
                        seen_ids.add(chunk["chunk_id"])
                        document_chunks.append(chunk)
                        retrieved_chunks.append(chunk)
            chunks_by_document[document_name] = document_chunks

        if not chunks_by_document.get(request.first_document_name):
            raise HTTPException(
                status_code=404,
                detail="No retrievable evidence was found for the first selected paper.",
            )
        if not chunks_by_document.get(request.second_document_name):
            raise HTTPException(
                status_code=404,
                detail="No retrievable evidence was found for the second selected paper.",
            )

        generator = get_answer_generator()
        result = generator.generate_comparison(
            question=request.question,
            first_document_name=request.first_document_name,
            second_document_name=request.second_document_name,
            retrieved_chunks=retrieved_chunks,
        )
        cited_documents = {
            citation.get("document_name")
            for citation in result["citations"]
            if citation.get("document_name")
        }
        has_both_documents = (
            request.first_document_name in cited_documents
            and request.second_document_name in cited_documents
        )
        verification = (
            {
                "status": "supported",
                "reason": "The response includes citations from both selected papers.",
            }
            if has_both_documents
            else {
                "status": "needs_review",
                "reason": "The comparison did not provide citations from both selected papers.",
            }
        )
        return {
            "question": request.question,
            "answer": result["answer"],
            "citations": result["citations"],
            "verification": verification,
        }
    except HTTPException:
        raise
    except Exception:
        logger.error(
            "Unhandled exception while processing POST /papers/compare:\n%s",
            _redact_sensitive_values(traceback.format_exc()),
        )
        if "All configured AI providers" in str(_redact_sensitive_values(traceback.format_exc())):
            raise HTTPException(
                status_code=503,
                detail="The comparison service is temporarily unavailable. Please try again shortly.",
            )
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while comparing the papers. Please try again.",
        )
