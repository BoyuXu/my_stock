"""Document cleaning utilities."""

import re
from typing import List

from src.utils.logging import LoggerMixin


class DocumentCleaner(LoggerMixin):
    """Clean and normalize document content for RAG usage."""

    def clean(self, content: str) -> str:
        """
        Clean document content by removing artifacts and normalizing whitespace.

        Args:
            content: Raw document text

        Returns:
            Cleaned text
        """
        self.logger.debug(f"Cleaning document ({len(content)} chars)")

        # 1. Remove common page headers/footers
        content = self._remove_page_markers(content)

        # 2. Remove horizontal line dividers
        content = self._remove_dividers(content)

        # 3. Normalize whitespace
        content = self._normalize_whitespace(content)

        # 4. Preserve structure (numbered lists, bullets)
        content = self._preserve_structure(content)

        # 5. Remove orphan punctuation
        content = self._clean_punctuation(content)

        self.logger.debug(f"Cleaned to {len(content)} chars")
        return content

    def _remove_page_markers(self, text: str) -> str:
        """Remove page numbers and headers/footers."""
        patterns = [
            r"^第?\s*\d+\s*页.*$",  # "第1页", "1页"
            r"^页码\s*[:：]?\s*\d+.*$",  # "页码: 1"
            r"^Page\s+\d+\s+of\s+\d+.*$",  # "Page 1 of 10"
            r"^\d+\s*/\s*\d+.*$",  # "1 / 10"
        ]

        lines = text.split("\n")
        filtered_lines = []

        for line in lines:
            line_stripped = line.strip()
            is_page_marker = False

            for pattern in patterns:
                if re.match(pattern, line_stripped, re.IGNORECASE):
                    is_page_marker = True
                    break

            if not is_page_marker:
                filtered_lines.append(line)

        return "\n".join(filtered_lines)

    def _remove_dividers(self, text: str) -> str:
        """Remove horizontal line dividers (e.g., '______', '------')."""
        patterns = [
            r"^[_\-=]{4,}$",  # Lines with only underscores, dashes, or equals
            r"^[─—]{3,}$",  # Chinese dashes
        ]

        lines = text.split("\n")
        filtered_lines = []

        for line in lines:
            line_stripped = line.strip()
            is_divider = False

            for pattern in patterns:
                if re.match(pattern, line_stripped):
                    is_divider = True
                    break

            if not is_divider:
                filtered_lines.append(line)

        return "\n".join(filtered_lines)

    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace while preserving paragraphs."""
        # Collapse multiple spaces into one
        text = re.sub(r"[ \t]+", " ", text)

        # Collapse multiple newlines (max 2)
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove trailing/leading whitespace per line
        lines = [line.strip() for line in text.split("\n")]
        text = "\n".join(lines)

        # Remove leading/trailing whitespace from entire text
        return text.strip()

    def _preserve_structure(self, text: str) -> str:
        """
        Preserve document structure like numbered lists.

        Ensure proper spacing around section headers and lists.
        """
        lines = text.split("\n")
        structured_lines = []

        for i, line in enumerate(lines):
            stripped = line.strip()

            # Detect numbered list items (1. 2. 3. or 一、二、三、)
            is_numbered = re.match(r"^(\d+[\.\、]|[一二三四五六七八九十]+[\、])", stripped)

            # Detect bullet points
            is_bullet = re.match(r"^[•\-\*]\s+", stripped)

            # Detect section headers (第X章)
            is_section = re.match(r"^第?[一二三四五六七八九十\d]+章", stripped)

            # Add extra newline before sections/lists for clarity
            if (is_numbered or is_bullet or is_section) and i > 0:
                prev_line = lines[i - 1].strip()
                if prev_line and not structured_lines[-1] == "":
                    structured_lines.append("")  # Add blank line

            structured_lines.append(line)

        return "\n".join(structured_lines)

    def _clean_punctuation(self, text: str) -> str:
        """Remove orphan punctuation and normalize Chinese punctuation."""
        # Remove lines with only punctuation
        lines = text.split("\n")
        filtered_lines = [
            line
            for line in lines
            if not re.match(r"^[\s\,\.\!\?\;，。！？；：]+$", line.strip())
        ]

        return "\n".join(filtered_lines)

    def detect_issues(self, content: str) -> List[str]:
        """
        Detect potential quality issues in document.

        Returns:
            List of issue descriptions
        """
        issues = []

        # Check for image references without images
        if re.search(r"(如图\d+|见图\d+|图\d+所示)", content):
            issues.append("文档引用了图片但未包含图片内容")

        # Check for very short content (likely parsing error)
        if len(content.strip()) < 100:
            issues.append("文档内容过短，可能解析失败")

        # Check for encoding issues (common pattern: garbled characters)
        if re.search(r"[������]{3,}", content):
            issues.append("检测到乱码字符，可能存在编码问题")

        # Check for excessive whitespace (sign of formatting issues)
        if content.count("\n\n\n") > 5:
            issues.append("文档包含过多空行")

        return issues
