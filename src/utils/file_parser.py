"""Document file parsing utilities."""

from pathlib import Path


def parse_knowledge_document(filepath: str | Path) -> str:
    """
    Extract text content from knowledge document.

    Supports multiple file formats: txt, md, pdf, docx.

    Args:
        filepath: Path to the document file

    Returns:
        Extracted text content

    Raises:
        ValueError: If file format is not supported
        FileNotFoundError: If file doesn't exist
        Exception: If parsing fails

    Examples:
        >>> content = parse_knowledge_document("strategy.pdf")
        >>> len(content) > 0
        True
    """
    path = Path(filepath)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    suffix = path.suffix.lower()

    if suffix in [".txt", ".md"]:
        return _parse_text_file(path)
    elif suffix == ".docx":
        return _parse_docx_file(path)
    elif suffix == ".pdf":
        return _parse_pdf_file(path)
    else:
        raise ValueError(f"Unsupported format: {suffix}. Supported: .txt, .md, .pdf, .docx")


def _parse_text_file(filepath: Path) -> str:
    """Parse plain text or markdown file."""
    try:
        return filepath.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        # Try with different encoding if UTF-8 fails
        return filepath.read_text(encoding="latin-1")


def _parse_docx_file(filepath: Path) -> str:
    """Parse Microsoft Word document."""
    try:
        from docx import Document
    except ImportError:
        raise ImportError(
            "python-docx is required to parse .docx files. Install it with: pip install python-docx"
        )

    doc = Document(filepath)
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
    return "\n".join(paragraphs)


def _parse_pdf_file(filepath: Path) -> str:
    """Parse PDF document."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError(
            "pypdf is required to parse .pdf files. Install it with: pip install pypdf"
        )

    reader = PdfReader(filepath)
    pages_text = []

    for page in reader.pages:
        text = page.extract_text()
        if text.strip():
            pages_text.append(text)

    return "\n".join(pages_text)


def count_words(text: str) -> int:
    """
    Count words in text.

    Args:
        text: Text content

    Returns:
        Number of words

    Examples:
        >>> count_words("Hello world, this is a test.")
        6
    """
    if not text:
        return 0

    # Simple word count: split by whitespace
    words = text.split()
    return len(words)


def truncate_text(text: str, max_chars: int = 500_000) -> tuple[str, bool]:
    """
    Truncate text to maximum character count.

    Args:
        text: Text content
        max_chars: Maximum number of characters

    Returns:
        Tuple of (truncated_text, was_truncated)

    Examples:
        >>> text, truncated = truncate_text("Hello world", max_chars=5)
        >>> text
        'Hello'
        >>> truncated
        True
    """
    if len(text) <= max_chars:
        return text, False

    return text[:max_chars], True
