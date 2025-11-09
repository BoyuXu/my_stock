"""Document import service for knowledge base."""

import time
from pathlib import Path
from typing import Dict, List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.knowledge_processor.document_cleaner import DocumentCleaner
from src.knowledge_processor.document_parser import DocumentParser
from src.knowledge_processor.slang_mapper import SlangMapper
from src.utils.logging import LoggerMixin


class DocumentImportService(LoggerMixin):
    """Service for importing and processing knowledge documents."""

    def __init__(self, vector_store=None):
        """
        Initialize document import service.

        Args:
            vector_store: Optional vector store for RAG
        """
        self.vector_store = vector_store
        self.parser = DocumentParser()
        self.cleaner = DocumentCleaner()
        self.slang_mapper = SlangMapper()

        # Initialize text splitter for chunking
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,  # ~200 tokens (1 token ≈ 4 chars)
            chunk_overlap=100,  # Preserve context across chunks
            length_function=len,
            separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],
        )

    def import_folder(
        self, folder_path: Path, categories: Dict[str, str] = None
    ) -> Dict[str, any]:
        """
        Import all documents from a folder structure.

        Args:
            folder_path: Path to root knowledge_doc folder
            categories: Optional mapping of subfolder names to categories
                       (e.g., {'strategy': '选股战法', 'mind': '心法'})

        Returns:
            {
                'total_files': int,
                'processed': int,
                'failed': int,
                'total_chunks': int,
                'slang_terms': int,
                'errors': List[str],
                'duration_ms': int
            }
        """
        start_time = time.time()

        if categories is None:
            categories = {
                "strategy": "选股战法",
                "knowledge": "股票知识",
                "mind": "交易心法",
                "market_trend": "市场趋势",
            }

        self.logger.info(f"Starting document import from {folder_path}")

        results = {
            "total_files": 0,
            "processed": 0,
            "failed": 0,
            "total_chunks": 0,
            "slang_terms": 0,
            "errors": [],
        }

        # First, parse slang mapping files
        slang_files = ["黑话映射.docx", "村委会以及其他黑话.docx"]
        for slang_file in slang_files:
            slang_path = folder_path / slang_file
            if slang_path.exists():
                try:
                    self.logger.info(f"Parsing slang mapping: {slang_file}")
                    self.slang_mapper.parse_mapping_file(slang_path)
                    results["slang_terms"] = len(self.slang_mapper.mappings)
                except Exception as e:
                    error_msg = f"Failed to parse {slang_file}: {e}"
                    self.logger.error(error_msg)
                    results["errors"].append(error_msg)

        # Process each category folder
        for subfolder_name, category_name in categories.items():
            subfolder = folder_path / subfolder_name
            if not subfolder.exists():
                self.logger.warning(f"Category folder not found: {subfolder}")
                continue

            self.logger.info(f"Processing category: {category_name} ({subfolder})")

            # Get all supported files
            files = []
            for ext in DocumentParser.SUPPORTED_FORMATS:
                files.extend(subfolder.glob(f"*{ext}"))

            results["total_files"] += len(files)

            for file_path in files:
                try:
                    self._process_single_file(file_path, category_name, results)
                    results["processed"] += 1
                except Exception as e:
                    error_msg = f"Failed to process {file_path.name}: {e}"
                    self.logger.error(error_msg)
                    results["errors"].append(error_msg)
                    results["failed"] += 1

        duration_ms = int((time.time() - start_time) * 1000)
        results["duration_ms"] = duration_ms

        self.logger.info(
            f"Import complete: {results['processed']}/{results['total_files']} files, "
            f"{results['total_chunks']} chunks, {results['slang_terms']} slang terms, "
            f"{duration_ms}ms"
        )

        return results

    def _process_single_file(
        self, file_path: Path, category: str, results: Dict
    ) -> None:
        """
        Process a single document file.

        Args:
            file_path: Path to document
            category: Document category
            results: Results dictionary to update
        """
        self.logger.debug(f"Processing: {file_path.name}")

        # Parse document
        parsed = self.parser.parse_file(file_path)

        # Clean content
        cleaned_content = self.cleaner.clean(parsed["content"])

        # Detect issues
        issues = self.cleaner.detect_issues(cleaned_content)
        if issues:
            for issue in issues:
                self.logger.warning(f"{file_path.name}: {issue}")
                results["errors"].append(f"{file_path.name}: {issue}")

        # Enrich with slang definitions if available
        if self.slang_mapper.mappings:
            cleaned_content = self._enrich_with_slang(cleaned_content)

        # Chunk content
        chunks = self.text_splitter.split_text(cleaned_content)
        results["total_chunks"] += len(chunks)

        self.logger.debug(
            f"  {file_path.name}: {len(cleaned_content)} chars -> {len(chunks)} chunks"
        )

        # Store in vector database if available
        if self.vector_store:
            # Prepare metadata for all chunks
            metadatas = [
                {
                    "filename": file_path.name,
                    "category": category,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "char_count": len(chunk_text),
                }
                for i, chunk_text in enumerate(chunks)
            ]

            # Add all chunks at once using the vectorstore's add_texts method
            self.vector_store.vectorstore.add_texts(
                texts=chunks,
                metadatas=metadatas,
            )

    def _enrich_with_slang(self, content: str) -> str:
        """
        Enrich content with inline slang definitions.

        Args:
            content: Original content

        Returns:
            Content with inline slang expansions
        """
        # Find relevant slang terms in this content
        relevant_terms = self.slang_mapper.get_relevant_terms(content, max_terms=20)

        # For each term, add inline definition on first occurrence
        enriched_content = content
        for term_info in relevant_terms:
            term = term_info["term"]
            definition = term_info["definition"]

            # Find first occurrence of term (not already enriched)
            pattern = f"{term}(?![\\[（])"  # Not followed by [ or （
            import re

            match = re.search(pattern, enriched_content)
            if match:
                # Replace first occurrence with enriched version
                enriched_term = f"{term}[{definition[:30]}...]"
                enriched_content = (
                    enriched_content[: match.start()]
                    + enriched_term
                    + enriched_content[match.end() :]
                )

        return enriched_content

    def get_slang_mapper(self) -> SlangMapper:
        """Get the slang mapper instance."""
        return self.slang_mapper
