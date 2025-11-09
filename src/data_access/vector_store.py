"""Vector store for RAG-based knowledge retrieval."""

from pathlib import Path
from uuid import UUID

from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

try:
    from langchain_community.embeddings import HuggingFaceEmbeddings

    HUGGINGFACE_AVAILABLE = True
except ImportError:
    HUGGINGFACE_AVAILABLE = False

from src.models.knowledge import KnowledgeDocument
from src.utils.logging import LoggerMixin


class KnowledgeVectorStore(LoggerMixin):
    """
    Vector store for RAG-based knowledge document retrieval.

    Uses ChromaDB for vector storage and supports both OpenAI embeddings
    (cloud) and HuggingFace embeddings (local).
    """

    def __init__(
        self,
        persist_dir: Path = Path("data/vector_db"),
        embedding_type: str = "openai",
        openai_api_key: str | None = None,
    ):
        """
        Initialize vector store.

        Args:
            persist_dir: Directory to persist vector database
            embedding_type: "openai" or "huggingface"
            openai_api_key: OpenAI API key (required for openai embedding_type)
        """
        self.persist_dir = persist_dir
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        # Initialize embeddings
        if embedding_type == "openai":
            if not openai_api_key:
                raise ValueError("OpenAI API key required for OpenAI embeddings")
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=openai_api_key,
                model="text-embedding-3-small",  # Cheaper and faster
            )
            self.logger.info("Using OpenAI embeddings (text-embedding-3-small)")
        elif embedding_type == "huggingface":
            if not HUGGINGFACE_AVAILABLE:
                raise ImportError(
                    "HuggingFace embeddings not available. "
                    "Install with: pip install sentence-transformers"
                )
            # Use a good multilingual model (supports Chinese + English)
            self.embeddings = HuggingFaceEmbeddings(
                model_name="paraphrase-multilingual-MiniLM-L12-v2"
            )
            self.logger.info("Using HuggingFace embeddings (multilingual)")
        else:
            raise ValueError(f"Unknown embedding_type: {embedding_type}")

        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,  # ~250 tokens
            chunk_overlap=200,  # Overlap for context
            length_function=len,
            separators=["\n\n", "\n", "。", "！", "？", ". ", "! ", "? ", " ", ""],
        )

        # Initialize or load vector store
        self.vectorstore = Chroma(
            persist_directory=str(self.persist_dir),
            embedding_function=self.embeddings,
            collection_name="knowledge_documents",
        )

        self.logger.info(f"Initialized vector store at {persist_dir}")

    def add_document(self, document: KnowledgeDocument, force_update: bool = False) -> int:
        """
        Add a knowledge document to the vector store.

        Args:
            document: KnowledgeDocument to add
            force_update: If True, remove existing chunks and re-add

        Returns:
            Number of chunks created
        """
        doc_id = str(document.id)

        # Check if document already exists
        existing = self.vectorstore.get(where={"doc_id": doc_id})
        if existing and existing["ids"] and not force_update:
            self.logger.info(f"Document {doc_id} already in vector store, skipping")
            return len(existing["ids"])

        # Remove existing if force_update
        if force_update and existing and existing["ids"]:
            self.vectorstore.delete(ids=existing["ids"])
            self.logger.info(f"Removed {len(existing['ids'])} existing chunks")

        # Split document into chunks
        chunks = self.text_splitter.split_text(document.content)

        if not chunks:
            self.logger.warning(f"No chunks created for document {doc_id}")
            return 0

        # Create metadata for each chunk
        metadatas = [
            {
                "doc_id": doc_id,
                "filename": document.filename,
                "category": document.category or "general",
                "chunk_id": i,
                "total_chunks": len(chunks),
            }
            for i in range(len(chunks))
        ]

        # Add to vector store
        self.vectorstore.add_texts(
            texts=chunks,
            metadatas=metadatas,
        )

        self.logger.info(
            f"Added document {document.filename} ({len(chunks)} chunks) to vector store"
        )

        return len(chunks)

    def remove_document(self, doc_id: UUID) -> int:
        """
        Remove a document from the vector store.

        Args:
            doc_id: Document UUID

        Returns:
            Number of chunks removed
        """
        doc_id_str = str(doc_id)
        existing = self.vectorstore.get(where={"doc_id": doc_id_str})

        if not existing or not existing["ids"]:
            self.logger.warning(f"Document {doc_id_str} not found in vector store")
            return 0

        chunk_ids = existing["ids"]
        self.vectorstore.delete(ids=chunk_ids)

        self.logger.info(
            f"Removed document {doc_id_str} ({len(chunk_ids)} chunks) from vector store"
        )

        return len(chunk_ids)

    def search_relevant(
        self,
        query: str,
        k: int = 5,
        filter_category: str | None = None,
        score_threshold: float = 0.0,
    ) -> list[dict]:
        """
        Search for relevant knowledge chunks.

        Args:
            query: Query text (e.g., "评估苹果公司的投资价值")
            k: Number of chunks to return
            filter_category: Optional category filter
            score_threshold: Minimum similarity score (0-1)

        Returns:
            List of dicts with keys: content, metadata, score
        """
        # Build filter
        where = {}
        if filter_category:
            where["category"] = filter_category

        # Perform similarity search
        results = self.vectorstore.similarity_search_with_score(
            query=query, k=k, filter=where if where else None
        )

        # Format results
        formatted_results = []
        for doc, score in results:
            # ChromaDB returns distance (lower is better)
            # Convert to similarity score (higher is better)
            similarity = 1 - score if score < 1 else 0

            if similarity >= score_threshold:
                formatted_results.append(
                    {
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "score": similarity,
                    }
                )

        self.logger.debug(
            f"Retrieved {len(formatted_results)} relevant chunks for query: '{query[:50]}...'"
        )

        return formatted_results

    def get_stats(self) -> dict:
        """
        Get statistics about the vector store.

        Returns:
            Dict with statistics
        """
        all_docs = self.vectorstore.get()

        # Count unique documents
        doc_ids = set()
        categories = {}

        if all_docs and all_docs["metadatas"]:
            for metadata in all_docs["metadatas"]:
                doc_id = metadata.get("doc_id")
                category = metadata.get("category", "general")

                if doc_id:
                    doc_ids.add(doc_id)

                if category not in categories:
                    categories[category] = 0
                categories[category] += 1

        return {
            "total_chunks": len(all_docs["ids"]) if all_docs and all_docs["ids"] else 0,
            "unique_documents": len(doc_ids),
            "categories": categories,
        }

    def clear_all(self) -> int:
        """
        Clear all documents from vector store.

        Returns:
            Number of chunks removed
        """
        all_docs = self.vectorstore.get()
        if all_docs and all_docs["ids"]:
            count = len(all_docs["ids"])
            self.vectorstore.delete(ids=all_docs["ids"])
            self.logger.warning(f"Cleared all {count} chunks from vector store")
            return count
        return 0
