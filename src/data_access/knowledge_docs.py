"""Knowledge document management service."""

import json
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from src.models.knowledge import KnowledgeDocument
from src.utils.exceptions import (
    DocumentNotFoundError,
    DuplicateDocumentError,
    FileTooLargeError,
    UnsupportedFormatError,
)
from src.utils.file_parser import count_words, parse_knowledge_document, truncate_text
from src.utils.logging import LoggerMixin
from src.utils.validators import calculate_file_checksum, validate_file_size


class KnowledgeDocService(LoggerMixin):
    """Service for managing knowledge documents."""

    def __init__(
        self,
        storage_dir: Path = Path("data/knowledge_docs"),
        vector_store=None,
        enable_rag: bool = False,
    ):
        """
        Initialize knowledge document service.

        Args:
            storage_dir: Directory to store uploaded documents
            vector_store: Optional KnowledgeVectorStore for RAG
            enable_rag: Enable automatic vectorization of documents
        """
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        self.metadata_file = self.storage_dir / "metadata.json"
        self.documents: dict[str, KnowledgeDocument] = {}
        self.vector_store = vector_store
        self.enable_rag = enable_rag

        self._load_metadata()

    def _load_metadata(self) -> None:
        """Load document metadata from JSON file."""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file) as f:
                    data = json.load(f)
                    for doc_data in data.get("documents", []):
                        doc = KnowledgeDocument(**doc_data)
                        self.documents[str(doc.id)] = doc
                self.logger.info(f"Loaded {len(self.documents)} documents from metadata")
            except Exception as e:
                self.logger.error(f"Failed to load metadata: {e}")
                self.documents = {}

    def _save_metadata(self) -> None:
        """Save document metadata to JSON file."""
        try:
            data = {"documents": [doc.model_dump(mode="json") for doc in self.documents.values()]}
            with open(self.metadata_file, "w") as f:
                json.dump(data, f, indent=2, default=str)
            self.logger.debug("Saved metadata to file")
        except Exception as e:
            self.logger.error(f"Failed to save metadata: {e}")

    async def add_knowledge_document(
        self,
        file_path: Path,
        category: str | None = None,
    ) -> KnowledgeDocument:
        """
        Upload and store a new knowledge document.

        Args:
            file_path: Path to uploaded file
            category: Optional categorization

        Returns:
            Created KnowledgeDocument entity

        Raises:
            UnsupportedFormatError: File format not supported
            FileTooLargeError: File exceeds 50MB limit
            DuplicateDocumentError: Same checksum already exists
        """
        # Validate file exists
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Validate file format
        supported_formats = [".txt", ".md", ".pdf", ".docx"]
        if file_path.suffix.lower() not in supported_formats:
            raise UnsupportedFormatError(file_path.suffix)

        # Validate file size
        max_size = 52_428_800  # 50MB
        if not validate_file_size(file_path, max_size):
            file_size = file_path.stat().st_size
            raise FileTooLargeError(file_size, max_size)

        # Calculate checksum
        checksum = calculate_file_checksum(file_path)

        # Check for duplicates
        for doc in self.documents.values():
            if doc.checksum == checksum:
                raise DuplicateDocumentError(checksum)

        # Parse document content
        content = parse_knowledge_document(file_path)
        content, was_truncated = truncate_text(content, max_chars=500_000)
        if was_truncated:
            self.logger.warning(f"Document {file_path.name} was truncated to 500,000 characters")

        # Create document entity
        doc_id = uuid4()
        stored_filename = f"{doc_id}{file_path.suffix}"
        stored_path = self.storage_dir / stored_filename

        # Copy file to storage
        import shutil

        shutil.copy2(file_path, stored_path)

        document = KnowledgeDocument(
            id=doc_id,
            filename=file_path.name,
            filepath=stored_path,
            content=content,
            file_size_bytes=file_path.stat().st_size,
            format=file_path.suffix.lower().lstrip("."),
            uploaded_at=datetime.now(),
            category=category,
            is_active=True,
            word_count=count_words(content),
            checksum=checksum,
        )

        # Store and save
        self.documents[str(doc_id)] = document
        self._save_metadata()

        self.logger.info(
            f"Added knowledge document: {file_path.name} "
            f"({document.word_count} words, {document.file_size_bytes} bytes)"
        )

        # Add to vector store if RAG is enabled
        if self.enable_rag and self.vector_store:
            try:
                chunks_count = self.vector_store.add_document(document)
                self.logger.info(f"Added document to vector store: {chunks_count} chunks created")
            except Exception as e:
                self.logger.error(f"Failed to add document to vector store: {e}")
                # Don't fail the entire operation if vectorization fails

        return document

    async def get_knowledge_document(self, doc_id: UUID) -> KnowledgeDocument:
        """
        Retrieve a knowledge document by ID.

        Args:
            doc_id: Document UUID

        Returns:
            KnowledgeDocument

        Raises:
            DocumentNotFoundError: ID doesn't exist
        """
        doc = self.documents.get(str(doc_id))
        if not doc:
            raise DocumentNotFoundError(str(doc_id))
        return doc

    async def list_knowledge_documents(
        self,
        active_only: bool = True,
        category: str | None = None,
    ) -> list[KnowledgeDocument]:
        """
        List all knowledge documents, optionally filtered.

        Args:
            active_only: Only return active documents
            category: Filter by category

        Returns:
            List of KnowledgeDocuments sorted by uploaded_at descending
        """
        docs = list(self.documents.values())

        if active_only:
            docs = [d for d in docs if d.is_active]

        if category:
            docs = [d for d in docs if d.category == category]

        # Sort by upload time, newest first
        docs.sort(key=lambda d: d.uploaded_at, reverse=True)

        return docs

    async def update_knowledge_document(
        self,
        doc_id: UUID,
        is_active: bool | None = None,
        category: str | None = None,
    ) -> KnowledgeDocument:
        """
        Update document metadata (not content).

        Args:
            doc_id: Document UUID
            is_active: New active status
            category: New category

        Returns:
            Updated KnowledgeDocument

        Raises:
            DocumentNotFoundError: ID doesn't exist
        """
        doc = await self.get_knowledge_document(doc_id)

        if is_active is not None:
            doc.is_active = is_active

        if category is not None:
            doc.category = category

        self.documents[str(doc_id)] = doc
        self._save_metadata()

        self.logger.info(
            f"Updated document {doc_id}: active={doc.is_active}, category={doc.category}"
        )
        return doc

    async def delete_knowledge_document(self, doc_id: UUID) -> bool:
        """
        Remove a knowledge document.

        Args:
            doc_id: Document UUID

        Returns:
            True if deleted

        Raises:
            DocumentNotFoundError: ID doesn't exist
        """
        doc = await self.get_knowledge_document(doc_id)

        # Delete stored file
        if doc.filepath.exists():
            doc.filepath.unlink()

        # Remove from vector store if RAG is enabled
        if self.enable_rag and self.vector_store:
            try:
                chunks_removed = self.vector_store.remove_document(doc_id)
                self.logger.info(
                    f"Removed document from vector store: {chunks_removed} chunks deleted"
                )
            except Exception as e:
                self.logger.error(f"Failed to remove document from vector store: {e}")

        # Remove from metadata
        del self.documents[str(doc_id)]
        self._save_metadata()

        self.logger.info(f"Deleted document {doc_id}: {doc.filename}")
        return True
