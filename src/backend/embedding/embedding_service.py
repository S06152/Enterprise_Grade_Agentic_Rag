"""
Enterprise Grade Agentic RAG Platform

Phase 4 - Hugging Face Embedding Service

Responsibilities:
- Generate document embeddings.
- Generate query embeddings.
- Use the approved MiniLM embedding model.
- Validate 384-dimensional embedding vectors.
- Support configurable batch processing.
- Retry transient embedding failures.
- Expose embedding model identity and version.

This service does not manage ChromaDB or database records.
"""

import logging
import math
import time

from typing import Sequence

from langchain_huggingface import HuggingFaceEmbeddings

from src.backend.core.config import get_settings


logger = logging.getLogger(__name__)


class EmbeddingServiceError(RuntimeError):
    """Raised when embedding generation fails."""


class EmbeddingValidationError(EmbeddingServiceError):
    """Raised when embedding input or output is invalid."""


class EmbeddingService:
    """
    Centralized Hugging Face embedding service.

    Uses the approved sentence-transformers/all-MiniLM-L6-v2
    model to generate 384-dimensional vectors.
    """

    def __init__(self) -> None:

        self.settings = get_settings()

        self.model_name = self.settings.EMBEDDING_MODEL_NAME

        self.model_version = (
            self.settings.EMBEDDING_MODEL_VERSION
        )

        self.embedding_dimensions = (
            self.settings.EMBEDDING_DIMENSIONS
        )

        self.batch_size = (
            self.settings.EMBEDDING_BATCH_SIZE
        )

        self.max_retries = (
            self.settings.EMBEDDING_MAX_RETRIES
        )

        if self.embedding_dimensions != 384:
            raise EmbeddingValidationError(
                "The approved embedding model requires "
                "exactly 384 dimensions."
            )

        if self.batch_size < 1:
            raise EmbeddingValidationError(
                "Embedding batch size must be positive."
            )

        if self.max_retries < 1:
            raise EmbeddingValidationError(
                "Embedding retry attempts must be positive."
            )

        try:
            self.embeddings = HuggingFaceEmbeddings(
                model_name=self.model_name,
                model_kwargs={
                    "device": "cpu",
                },
                encode_kwargs={
                    "normalize_embeddings": True,
                    "batch_size": self.batch_size,
                },
            )

        except Exception as exc:

            logger.exception(
                "Failed to initialize Hugging Face "
                "embedding model."
            )

            raise EmbeddingServiceError(
                "Embedding model initialization failed."
            ) from exc

    # ==================================================
    # Input Validation
    # ==================================================

    @staticmethod
    def _validate_text(text: str) -> str:

        if not isinstance(text, str):
            raise EmbeddingValidationError(
                "Embedding input must be a string."
            )

        if not text.strip():
            raise EmbeddingValidationError(
                "Embedding input cannot be empty."
            )

        return text

    # ==================================================
    # Embedding Dimension Validation
    # ==================================================

    def _validate_vector(
        self,
        vector: Sequence[float],
    ) -> list[float]:

        if len(vector) != self.embedding_dimensions:
            raise EmbeddingValidationError(
                "Invalid embedding dimensions. "
                f"Expected {self.embedding_dimensions}, "
                f"received {len(vector)}."
            )

        validated_vector = []

        for value in vector:

            if isinstance(value, bool) or not isinstance(
                value,
                (int, float),
            ):
                raise EmbeddingValidationError(
                    "Embedding vector contains "
                    "a non-numeric value."
                )

            numeric_value = float(value)

            if not math.isfinite(numeric_value):
                raise EmbeddingValidationError(
                    "Embedding vector contains "
                    "a non-finite value."
                )

            validated_vector.append(numeric_value)

        return validated_vector

    # ==================================================
    # Retry Handling
    # ==================================================

    def _execute_with_retry(
        self,
        operation,
    ):

        for attempt in range(1, self.max_retries + 1):

            try:
                return operation()

            except EmbeddingValidationError:
                raise

            except Exception as exc:

                logger.warning(
                    "Embedding operation failed. "
                    "Attempt %s of %s.",
                    attempt,
                    self.max_retries,
                )

                if attempt >= self.max_retries:

                    raise EmbeddingServiceError(
                        "Embedding generation failed "
                        "after maximum retry attempts."
                    ) from exc

                retry_delay = min(
                    2 ** (attempt - 1),
                    8,
                )

                time.sleep(retry_delay)

        raise EmbeddingServiceError(
            "Embedding generation could not complete."
        )

    # ==================================================
    # Document Embedding Generation
    # ==================================================

    def embed_documents(
        self,
        texts: Sequence[str],
    ) -> list[list[float]]:

        if isinstance(texts, (str, bytes)):
            raise EmbeddingValidationError(
                "Document embeddings require "
                "a sequence of strings."
            )

        if not texts:
            return []

        validated_texts = [
            self._validate_text(text)
            for text in texts
        ]

        all_vectors = []

        for start in range(
            0,
            len(validated_texts),
            self.batch_size,
        ):

            batch = validated_texts[
                start:start + self.batch_size
            ]

            vectors = self._execute_with_retry(
                lambda: self.embeddings.embed_documents(
                    batch
                )
            )

            if len(vectors) != len(batch):
                raise EmbeddingValidationError(
                    "Embedding model returned an "
                    "unexpected number of vectors."
                )

            for vector in vectors:

                all_vectors.append(
                    self._validate_vector(vector)
                )

        logger.info(
            "Generated %s document embeddings "
            "using model %s.",
            len(all_vectors),
            self.model_name,
        )

        return all_vectors

    # ==================================================
    # Query Embedding Generation
    # ==================================================

    def embed_query(
        self,
        query: str,
    ) -> list[float]:
        validated_query = self._validate_text(query)

        vector = self._execute_with_retry(
            lambda: self.embeddings.embed_query(
                validated_query
            )
        )

        return self._validate_vector(vector)

    # ==================================================
    # Model Information
    # ==================================================

    def get_model_info(self) -> dict:

        return {
            "model_name": self.model_name,
            "model_version": self.model_version,
            "embedding_dimensions": (
                self.embedding_dimensions
            ),
            "batch_size": self.batch_size,
            "max_retries": self.max_retries,
        }