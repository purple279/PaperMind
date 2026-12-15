import os
import json
import logging
import re

from dotenv import load_dotenv
from google import genai
from google.genai import types
from openai import OpenAI

load_dotenv()

logger = logging.getLogger("uvicorn.error")

def _safe_exception_detail(error: Exception) -> str:
    detail = str(error)

    for name, value in os.environ.items():
        if value and re.search(
            r"(?:API_KEY|ACCESS_KEY|PRIVATE_KEY|SECRET|TOKEN|PASSWORD|CREDENTIAL)",
            name,
            re.IGNORECASE,
        ):
            detail = detail.replace(value, "[REDACTED]")

    detail = re.sub(
        r"(?i)(authorization\s*[:=]\s*(?:bearer\s+)?|bearer\s+)[^\s,;\"']+",
        r"\1[REDACTED]",
        detail,
    )
    detail = re.sub(
        r"\b(?:gsk_[A-Za-z0-9_-]+|AIza[A-Za-z0-9_-]+|sk-[A-Za-z0-9_-]+)\b",
        "[REDACTED]",
        detail,
    )
    return detail[:1000]


class AnswerGenerator:

    def __init__(
        self,
        model_name="gemini-3.8-flash",
        groq_model="openai/gpt-oss-20b"
    ):

        gemini_key = os.getenv("GEMINI_API_KEY")
        groq_key = os.getenv("GROQ_API_KEY")

        if not gemini_key and not groq_key:
            raise ValueError(
                "No AI provider API key found. Configure Gemini or Groq."
            )

        self.gemini_client = (
            genai.Client(
                api_key=gemini_key,
                http_options=types.HttpOptions(timeout=30_000),
            )
            if gemini_key else None
        )

        self.groq_client = (
            OpenAI(
                api_key=groq_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=30.0,
                max_retries=0
            )
            if groq_key else None
        )

        self.model_name = model_name
        self.groq_model = groq_model

    def _generate_text(self, prompt: str) -> str:

        if self.gemini_client:

            try:
                logger.info(
                    "Provider Gemini: request started (model=%s).",
                    self.model_name,
                )
                response = self.gemini_client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )

                if response.text and response.text.strip():
                    logger.info("Provider Gemini: request succeeded.")
                    return response.text.strip()

                raise RuntimeError("Gemini returned an empty response.")

            except Exception as error:
                logger.warning(
                    "Provider Gemini: request failed (%s): %s",
                    type(error).__name__,
                    _safe_exception_detail(error),
                )

        if self.groq_client:

            try:
                logger.info(
                    "Provider Groq: fallback started (model=%s).",
                    self.groq_model,
                )
                response = self.groq_client.chat.completions.create(
                    model=self.groq_model,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                )

                content = response.choices[0].message.content

                if content and content.strip():
                    logger.info("Provider Groq: request succeeded.")
                    return content.strip()

                raise RuntimeError("Groq returned an empty response.")

            except Exception as error:
                logger.error(
                    "Provider Groq: request failed (%s): %s",
                    type(error).__name__,
                    _safe_exception_detail(error),
                )

        raise RuntimeError(
            "All configured AI providers are currently unavailable. "
            "Please try again later."
        )

    @staticmethod
    def _parse_json(raw_response: str) -> dict:

        raw_response = raw_response.strip()

        if raw_response.startswith("```"):
            raw_response = raw_response.split("\n", 1)[-1]
            raw_response = raw_response.rsplit("```", 1)[0].strip()

        try:
            raw_response = re.sub(
                r'(?<!\\)\\(?!["\\/bfnrtu])',
                r'\\\\',
                raw_response,
            )
            result = json.loads(raw_response, strict=False)

        except json.JSONDecodeError as error:
            raise ValueError(
                "The AI provider returned an invalid JSON response."
            ) from error

        if not isinstance(result, dict):
            raise ValueError("The AI provider returned an invalid response.")

        return result

    def generate_chat_response(self, message: str) -> str:

        prompt = f"""
        You are PaperMind, a friendly and intelligent AI research assistant.

        Respond naturally to the user's message.

        Guidelines:
        1. Be friendly, warm, and conversational.
        2. Respond naturally to greetings and casual questions.
        3. If asked to introduce yourself, explain that you are PaperMind,
           an AI assistant designed to help explore, understand,
           and analyze research papers.
        4. Explain your capabilities when asked.
        5. Keep simple conversations concise.
        6. Do not pretend to have human feelings or experiences.
        7. Use plain text.
        8. Do not return JSON.
        9. Do not mention internal implementation details.

        User message:
        {message}
        """

        return self._generate_text(prompt)

    def classify_question(self, question: str) -> dict:

        prompt = f"""
        You are the question-routing component of PaperMind,
        an intelligent AI research assistant.

        Classify the user's question into exactly one category.

        GENERAL:
        The user wants general knowledge, explanations, definitions,
        casual conversation, or ordinary AI assistance.
        No uploaded-paper evidence is required.

        PAPER:
        The user explicitly wants information about an uploaded
        research paper, its contents, methodology, findings,
        contributions, limitations, or conclusions.

        HYBRID:
        The user wants an explanation or analysis combining
        uploaded-paper evidence with general knowledge.

        Also classify the scope.

        OVERVIEW:
        The question asks for a broad understanding, summary,
        overview, or overall analysis of a paper.

        SPECIFIC:
        The question asks about a particular concept, method,
        experiment, result, or detail.

        Return ONLY valid JSON:

        {{
            "category": "general, paper, or hybrid",
            "scope": "overview or specific"
        }}

        Examples:

        "What is RAG?"
        -> general, specific

        "Explain transformers."
        -> general, specific

        "What is this paper about?"
        -> paper, overview

        "Summarize this research."
        -> paper, overview

        "What are the limitations of this paper?"
        -> paper, specific

        "Explain the attention mechanism used in this paper."
        -> hybrid, specific

        "Compare this paper's approach with existing methods."
        -> hybrid, specific

        "How are transformers used in this paper?"
        -> hybrid, specific

        User question:
        {question}
        """

        try:

            raw_response = self._generate_text(prompt)
            result = self._parse_json(raw_response)

            category = result.get("category")
            scope = result.get("scope")

            if category not in {"general", "paper", "hybrid"}:
                raise ValueError("Invalid question category.")

            if scope not in {"overview", "specific"}:
                raise ValueError("Invalid question scope.")

            return {
                "category": category,
                "scope": scope
            }

        except Exception as error:

            logger.warning(
                "Question classification failed. "
                "Using fallback classification: %s",
                _safe_exception_detail(error)
            )

            normalized = question.lower()

            paper_references = [
                "this paper",
                "the paper",
                "this research",
                "the research",
                "this study",
                "the study",
                "the authors",
                "according to the paper",
                "in the paper",
                "in this research"
            ]

            overview_references = [
                "what is this paper about",
                "what is the paper about",
                "summarize this paper",
                "summarize the paper",
                "overview of this paper",
                "understanding of this paper",
                "overall contribution"
            ]

            if any(term in normalized for term in overview_references):

                return {
                    "category": "paper",
                    "scope": "overview"
                }

            if any(term in normalized for term in paper_references):

                return {
                    "category": "hybrid",
                    "scope": "specific"
                }

            return {
                "category": "general",
                "scope": "specific"
            }

    @staticmethod
    def _format_conversation_history(conversation_history: list[dict] | None) -> str:
        if not conversation_history:
            return "No previous conversation."

        parts = []
        for message in conversation_history[-10:]:
            role = str(message.get("role", "user")).upper()
            content = str(message.get("content", "")).strip()
            if content:
                parts.append(f"{role}: {content}")
        return "\n".join(parts)

    def generate_comparison(
        self,
        question: str,
        first_document_name: str,
        second_document_name: str,
        retrieved_chunks: list[dict]
    ):
        if not retrieved_chunks:
            return {
                "answer": (
                    "I couldn't retrieve enough relevant passages from either "
                    "selected paper to establish a comparison."
                ),
                "citations": []
            }

        context_parts = []
        for chunk in retrieved_chunks:
            metadata = chunk["metadata"]
            chunk_text = str(chunk["text"]).strip()
            if len(chunk_text) > 900:
                chunk_text = chunk_text[:900].rstrip() + "..."
            context_parts.append(
                f"""
                Chunk ID: {chunk['chunk_id']}
                Document: {metadata.get('document_name', 'Unknown')}
                Section: {metadata.get('section', 'Unknown')}
                Pages: {metadata.get('page_start', '?')} - {metadata.get('page_end', '?')}

                Content:
                {chunk_text}
                """
            )
        evidence_text = "\n\n".join(context_parts)

        prompt = f"""
        You are PaperMind, a research comparison assistant.

        Compare the following two selected documents:
        FIRST PAPER: {first_document_name}
        SECOND PAPER: {second_document_name}

        Use ONLY the supplied evidence. Do not invent relationships.

        Structure the answer with these sections:
        ### Overview of both papers
        ### Similarities
        ### Differences
        ### Relationship between the research works
        ### Comparative analysis
        ### Conclusion

        Requirements:
        1. Explain the contribution of each paper separately.
        2. Integrate the evidence into one comparison.
        3. Cite only chunk IDs from the supplied context.
        4. For "Which paper is better?", compare meaningful criteria instead of
           making an unsupported overall judgment.
        5. Clearly state if evidence is insufficient to establish a relationship.
        6. Distinguish direct evidence from general explanatory context.

        Return ONLY valid JSON:
        {{
            "answer": "The structured Markdown comparison",
            "cited_chunk_ids": ["chunk_id_1", "chunk_id_2"]
        }}

        Evidence:
        {evidence_text}

        User question:
        {question}
        """

        raw_response = self._generate_text(prompt)
        result = self._parse_json(raw_response)
        answer = result.get("answer", "")
        cited_chunk_ids = result.get("cited_chunk_ids", [])
        if not isinstance(answer, str) or not isinstance(cited_chunk_ids, list):
            raise ValueError("Invalid comparison response structure.")

        retrieved_ids = {chunk["chunk_id"] for chunk in retrieved_chunks}
        valid_ids = list(dict.fromkeys(
            chunk_id for chunk_id in cited_chunk_ids
            if isinstance(chunk_id, str) and chunk_id in retrieved_ids
        ))
        citations = []
        for chunk in retrieved_chunks:
            if chunk["chunk_id"] in valid_ids:
                metadata = chunk["metadata"]
                citations.append({
                    "chunk_id": chunk["chunk_id"],
                    "document_name": metadata.get("document_name"),
                    "section": metadata.get("section"),
                    "page_start": metadata.get("page_start"),
                    "page_end": metadata.get("page_end")
                })
        return {"answer": answer, "citations": citations}

    def generate_hybrid_answer(
        self,
        question: str,
        retrieved_chunks: list[dict],
        conversation_history: list[dict] | None = None
    ):

        context_parts = []

        for chunk in retrieved_chunks:

            metadata = chunk["metadata"]

            context_parts.append(
                f"""
                Chunk ID: {chunk['chunk_id']}
                Document: {metadata.get('document_name', 'Unknown')}
                Section: {metadata.get('section', 'Unknown')}
                Pages: {metadata.get('page_start', '?')} -
                       {metadata.get('page_end', '?')}

                Content:
                {chunk['text']}
                """
            )

        context = "\n\n".join(context_parts)
        history = self._format_conversation_history(conversation_history)

        if not context:
            context = "No relevant passages were retrieved from the uploaded papers."

        prompt = f"""
        You are PaperMind, an intelligent AI research assistant.

        Answer the user's question by combining research evidence
        with your general knowledge when appropriate.

        RESEARCH CONTEXT:
        {context}

        PREVIOUS CONVERSATION:
        {history}

        USER QUESTION:
        {question}

        REQUIREMENTS:

        1. Explain what the uploaded research context actually states.
        2. Clearly distinguish paper-based information from general knowledge.
        3. Never invent claims about the uploaded paper.
        4. Use general knowledge to explain concepts, provide examples,
           and add useful background.
        5. If no relevant paper evidence is available, explicitly say so.
        6. Never pretend general knowledge came from the uploaded paper.
        7. Cite only chunk IDs present in the supplied context.
        8. Give a useful, well-structured answer.

        Return ONLY valid JSON:

        {{
            "paper_answer": "Information supported by the research context.",
            "general_explanation": "Additional explanation from general knowledge.",
            "cited_chunk_ids": []
        }}
        """

        raw_response = self._generate_text(prompt)
        result = self._parse_json(raw_response)

        paper_answer = result.get("paper_answer", "")
        general_explanation = result.get("general_explanation", "")
        cited_chunk_ids = result.get("cited_chunk_ids", [])

        if (
            not isinstance(paper_answer, str)
            or not isinstance(general_explanation, str)
            or not isinstance(cited_chunk_ids, list)
        ):
            raise ValueError("Invalid hybrid answer response structure.")

        retrieved_ids = {
            chunk["chunk_id"]
            for chunk in retrieved_chunks
        }

        valid_ids = list(dict.fromkeys(
            chunk_id
            for chunk_id in cited_chunk_ids
            if isinstance(chunk_id, str)
            and chunk_id in retrieved_ids
        ))

        citations = []

        for chunk in retrieved_chunks:

            if chunk["chunk_id"] in valid_ids:

                metadata = chunk["metadata"]

                citations.append({
                    "chunk_id": chunk["chunk_id"],
                    "document_name": metadata.get("document_name"),
                    "section": metadata.get("section"),
                    "page_start": metadata.get("page_start"),
                    "page_end": metadata.get("page_end")
                })

        answer_parts = []

        if paper_answer.strip():

            answer_parts.append(
                "### What the research paper says\n\n"
                + paper_answer.strip()
            )

        else:

            answer_parts.append(
                "### What the research paper says\n\n"
                "I couldn't retrieve sufficient evidence from the "
                "uploaded paper to make a paper-specific claim."
            )

        if general_explanation.strip():

            answer_parts.append(
                "### Additional explanation\n\n"
                + general_explanation.strip()
            )

        return {
            "answer": "\n\n".join(answer_parts),
            "paper_answer": paper_answer,
            "citations": citations
        }


    # --------------------------------------------------
    # General AI knowledge responses
    # --------------------------------------------------

    def generate_general_response(
        self,
        message: str,
        conversation_history: list[dict] | None = None
    ) -> str:
        history = self._format_conversation_history(conversation_history)

        prompt = f"""
        You are PaperMind, an intelligent AI research assistant.

        Answer the user's question using your general knowledge.
        Use the previous conversation to resolve pronouns and follow-up references.

        Guidelines:
        1. Answer naturally and directly.
        2. Explain technical concepts clearly.
        3. Use examples when useful.
        4. For educational explanations, use clear Markdown headings, short
           paragraphs, lists or tables when useful, worked examples, formulas,
           and a concise summary.
        4. Do not claim that every answer must be present in an uploaded paper.
        5. Do not invent factual information.
        6. If something is uncertain, explain the uncertainty.
        7. Keep simple questions concise.
        8. Give detailed explanations when requested.
        9. Use plain text or readable Markdown.
        10. Do not return JSON.

        Previous conversation:
        {history}

        User question:
        {message}
        """

        return self._generate_text(prompt)

    def generate_answer(
        self,
        question: str,
        retrieved_chunks: list[dict],
        conversation_history: list[dict] | None = None
    ):

        if not retrieved_chunks:
            return {
                "answer": (
                    "I couldn't find relevant information "
                    "in the research papers."
                ),
                "citations": []
            }

        context_parts = []

        for chunk in retrieved_chunks:

            metadata = chunk["metadata"]

            context_parts.append(
                f"""
                Chunk ID: {chunk['chunk_id']}
                Document: {metadata.get('document_name', 'Unknown')}
                Section: {metadata.get('section', 'Unknown')}
                Pages: {metadata.get('page_start', '?')} -
                       {metadata.get('page_end', '?')}

                Content:
                {chunk['text']}
                """
            )

        context = "\n\n".join(context_parts)
        history = self._format_conversation_history(conversation_history)

        prompt = f"""
        You are a research paper assistant.

        Answer the question using ONLY the provided research context.
        Use the previous conversation only to resolve follow-up references.
        Do not use it as evidence for factual claims.

        Rules:
        1. Do not use your pretrained knowledge.
        2. Do not invent facts.
        3. If the context does not contain the answer, clearly say so.
        4. Provide a clear and well-structured answer.
        5. Include the exact chunk IDs that support your answer.
        6. Only cite chunk IDs present in the supplied context.

        Return ONLY valid JSON in this exact format:

        {{
            "answer": "Your answer here",
            "cited_chunk_ids": [
                "chunk_id_1",
                "chunk_id_2"
            ]
        }}

        Research context:
        {context}

        Previous conversation:
        {history}

        User question:
        {question}
        """

        raw_response = self._generate_text(prompt)
        result = self._parse_json(raw_response)

        answer = result.get("answer", "")
        cited_chunk_ids = result.get("cited_chunk_ids", [])

        if (
            not isinstance(answer, str)
            or not isinstance(cited_chunk_ids, list)
        ):
            raise ValueError("Invalid research answer response structure.")

        retrieved_ids = {
            chunk["chunk_id"]
            for chunk in retrieved_chunks
        }

        valid_citation_ids = list(dict.fromkeys(
            chunk_id
            for chunk_id in cited_chunk_ids
            if isinstance(chunk_id, str)
            and chunk_id in retrieved_ids
        ))

        citations = []

        for chunk in retrieved_chunks:

            if chunk["chunk_id"] in valid_citation_ids:

                metadata = chunk["metadata"]

                citations.append({
                    "chunk_id": chunk["chunk_id"],
                    "document_name": metadata.get("document_name"),
                    "section": metadata.get("section"),
                    "page_start": metadata.get("page_start"),
                    "page_end": metadata.get("page_end")
                })

        return {
            "answer": answer,
            "citations": citations
        }

    def verify_answer(
        self,
        answer: str,
        citations: list[dict],
        retrieved_chunks: list[dict]
    ):

        if not citations:
            return {
                "status": "not_verifiable",
                "reason": "No citations were provided."
            }

        cited_ids = {
            citation["chunk_id"]
            for citation in citations
        }

        evidence = []

        for chunk in retrieved_chunks:

            if chunk["chunk_id"] in cited_ids:

                evidence.append(
                    f"""
                    Chunk ID: {chunk['chunk_id']}
                    Content:
                    {chunk['text']}
                    """
                )

        evidence_text = "\n\n".join(evidence)

        prompt = f"""
        You are an evidence verification assistant.

        Check whether the answer is supported by the cited research passages.

        Answer:
        {answer}

        Cited evidence:
        {evidence_text}

        Return ONLY valid JSON in this format:

        {{
            "status": "supported or needs_review",
            "reason": "Brief explanation"
        }}

        Rules:
        1. Mark supported only if the evidence supports the answer's main claims.
        2. Mark needs_review if claims are unsupported, contradictory,
           or go beyond the provided evidence.
        3. Do not use pretrained knowledge.
        4. Do not invent evidence.
        """

        raw_response = self._generate_text(prompt)
        result = self._parse_json(raw_response)

        if result.get("status") not in {
            "supported",
            "needs_review"
        }:
            raise ValueError("Unexpected verification status.")

        if not isinstance(result.get("reason"), str):
            raise ValueError("Invalid verification reason.")

        return result
