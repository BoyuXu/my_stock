"""Document parser supporting multiple formats."""

import re
from pathlib import Path
from typing import Dict, Optional

from docx import Document
from src.utils.logging import LoggerMixin


class DocumentParser(LoggerMixin):
    """Parse documents from various formats (.docx, .pdf, .txt, .md)."""

    SUPPORTED_FORMATS = {".docx", ".pdf", ".txt", ".md"}

    def parse_file(self, file_path: Path) -> Dict[str, any]:
        """
        Parse a document file and extract text content.

        Args:
            file_path: Path to document file

        Returns:
            {
                'content': str,  # Extracted text content
                'filename': str,
                'format': str,   # File extension
                'char_count': int,
                'metadata': dict  # Additional metadata
            }

        Raises:
            ValueError: Unsupported file format
            FileNotFoundError: File doesn't exist
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        suffix = file_path.suffix.lower()
        if suffix not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported format: {suffix}. Supported: {self.SUPPORTED_FORMATS}"
            )

        self.logger.info(f"Parsing {suffix} file: {file_path.name}")

        # Route to appropriate parser
        if suffix == ".docx":
            content = self._parse_docx(file_path)
        elif suffix == ".pdf":
            content = self._parse_pdf(file_path)
        elif suffix in {".txt", ".md"}:
            content = self._parse_text(file_path)

        metadata = {
            "has_image_references": self._detect_image_references(content),
            "has_tables": self._detect_tables(content),
        }

        return {
            "content": content,
            "filename": file_path.name,
            "format": suffix,
            "char_count": len(content),
            "metadata": metadata,
        }

    def _parse_docx(self, file_path: Path) -> str:
        """Parse .docx file using python-docx."""
        try:
            doc = Document(file_path)
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            content = "\n".join(paragraphs)

            # Also extract text from tables if present
            for table in doc.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        content += "\n" + " | ".join(cells)

            return content

        except Exception as e:
            self.logger.error(f"Failed to parse .docx file {file_path}: {e}")
            raise

    def _parse_pdf(self, file_path: Path) -> str:
        """Parse .pdf file using pdfplumber or PyPDF2."""
        try:
            # Try pdfplumber first (better text extraction)
            try:
                import pdfplumber

                with pdfplumber.open(file_path) as pdf:
                    pages = []
                    for page in pdf.pages:
                        text = page.extract_text()
                        if text:
                            pages.append(text)
                    return "\n".join(pages)

            except ImportError:
                # Fallback to PyPDF2
                import PyPDF2

                with open(file_path, "rb") as f:
                    reader = PyPDF2.PdfReader(f)
                    pages = []
                    for page in reader.pages:
                        text = page.extract_text()
                        if text:
                            pages.append(text)
                    return "\n".join(pages)

        except Exception as e:
            self.logger.error(f"Failed to parse .pdf file {file_path}: {e}")
            raise

    def _parse_text(self, file_path: Path) -> str:
        """Parse plain text or markdown file."""
        try:
            # Try UTF-8 first, fallback to GB2312 for Chinese files
            for encoding in ["utf-8", "gb2312", "gbk"]:
                try:
                    with open(file_path, "r", encoding=encoding) as f:
                        return f.read()
                except UnicodeDecodeError:
                    continue

            # If all encodings fail, read as binary and decode with errors ignored
            with open(file_path, "rb") as f:
                return f.read().decode("utf-8", errors="ignore")

        except Exception as e:
            self.logger.error(f"Failed to parse text file {file_path}: {e}")
            raise

    def _detect_image_references(self, content: str) -> bool:
        """Detect if content references images."""
        patterns = [
            r"如图\d+",  # "如图1", "如图2"
            r"见图\d+",  # "见图1"
            r"图\d+所示",  # "图1所示"
            r"\[图\d+\]",  # "[图1]"
        ]
        for pattern in patterns:
            if re.search(pattern, content):
                return True
        return False

    def _detect_tables(self, content: str) -> bool:
        """Detect if content contains tables (pipe-separated)."""
        # Simple heuristic: multiple lines with pipe separators
        lines_with_pipes = [line for line in content.split("\n") if "|" in line]
        return len(lines_with_pipes) >= 2
