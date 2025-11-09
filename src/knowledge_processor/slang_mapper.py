"""Slang/jargon mapping parser for trading terminology."""

import re
from pathlib import Path
from typing import Dict, List

from docx import Document
from src.utils.logging import LoggerMixin


class SlangMapper(LoggerMixin):
    """Parse and manage trading slang/jargon mappings."""

    def __init__(self):
        """Initialize slang mapper."""
        self.mappings: Dict[str, Dict] = {}
        self.categories: Dict[str, List[str]] = {}

    def parse_mapping_file(self, file_path: Path) -> Dict[str, Dict]:
        """
        Parse slang mapping file (黑话映射.docx).

        Expected format:
        第X章 类别名称
        术语名称：定义文字。补充说明：详细解释。

        Args:
            file_path: Path to mapping .docx file

        Returns:
            {
                'term': {
                    'definition': str,
                    'supplementary': str,
                    'category': str,
                    'aliases': List[str]
                },
                ...
            }
        """
        self.logger.info(f"Parsing slang mapping file: {file_path}")

        doc = Document(file_path)
        full_text = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])

        # Split into chapters
        chapters = self._split_chapters(full_text)

        mappings = {}
        for chapter in chapters:
            category = chapter["category"]
            entries = self._extract_entries(chapter["content"])

            for entry in entries:
                term = entry["term"]
                mappings[term] = {
                    "definition": entry["definition"],
                    "supplementary": entry.get("supplementary", ""),
                    "category": category,
                    "aliases": self._extract_aliases(term, entry["definition"]),
                }

                # Store category index
                if category not in self.categories:
                    self.categories[category] = []
                self.categories[category].append(term)

        self.mappings = mappings
        self.logger.info(
            f"Parsed {len(mappings)} slang terms across {len(self.categories)} categories"
        )

        return mappings

    def _split_chapters(self, text: str) -> List[Dict]:
        """Split text into chapters (第一章, 第二章, etc.)."""
        chapters = []

        # Pattern: 第X章 标题
        chapter_pattern = r"第([一二三四五六七八九十百]+)章\s+([^\n]+)"
        matches = list(re.finditer(chapter_pattern, text))

        for i, match in enumerate(matches):
            chapter_num = match.group(1)
            chapter_title = match.group(2).strip()

            # Extract content until next chapter or end
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            content = text[start:end].strip()

            chapters.append(
                {"number": chapter_num, "category": chapter_title, "content": content}
            )

        return chapters

    def _extract_entries(self, content: str) -> List[Dict]:
        """
        Extract term-definition pairs from chapter content.

        Format: 术语定义文字。补充说明：详细解释。
        Or: 术语/别名定义文字。补充说明：详细解释。
        """
        entries = []

        # Split by single newline (each paragraph is an entry)
        raw_entries = [e.strip() for e in content.split("\n") if e.strip()]

        # Skip the first entry if it looks like a chapter description
        # (usually starts with "这是", "聚焦", "纯技术", etc.)
        if raw_entries and any(
            raw_entries[0].startswith(prefix)
            for prefix in ["这是", "聚焦", "纯技术", "是", "主要"]
        ):
            raw_entries = raw_entries[1:]

        for raw_entry in raw_entries:
            # Skip if too short (likely noise)
            if len(raw_entry) < 10:
                continue

            # Try to parse entry
            entry = self._parse_single_entry(raw_entry)
            if entry:
                entries.append(entry)

        return entries

    def _parse_single_entry(self, text: str) -> Dict | None:
        """
        Parse a single entry.

        Expected format:
        术语名称定义部分。补充说明：补充部分。

        Actual examples:
        - 少妇战法Z哥核心短线交易策略总纲，核心逻辑是...。补充说明：...
        - B1最佳买点，指股价经调整后...。补充说明：...
        - 白线（短期趋势线）Z哥自定义核心指标线...。补充说明：...

        Returns:
            {'term': str, 'definition': str, 'supplementary': str}
        """
        # Split by "补充说明："
        parts = re.split(r"补充说明[：:]", text, maxsplit=1)

        if len(parts) >= 1:
            main_part = parts[0].strip()
            supplementary = parts[1].strip() if len(parts) > 1 else ""

            # Strategy: Find where the term ends by looking for definition starters
            # Definition starters are common words that begin the actual definition
            # Note: "又称" often appears in parentheses as part of term, so skip if in (...)
            definition_starters = ["Z哥", "指股", "泛指", "特指", "A股", "典型", "模仿", "错过", "强调"]

            # Find the earliest occurrence of a definition starter (outside of parentheses)
            term_end_pos = -1
            for starter in definition_starters:
                pos = main_part.find(starter)
                if pos > 0:  # Found and not at start
                    # Check if this occurrence is inside parentheses
                    # Count opening and closing parens before this position
                    before = main_part[:pos]
                    open_count = before.count("（")
                    close_count = before.count("）")
                    if open_count == close_count:  # Not inside parentheses
                        if term_end_pos == -1 or pos < term_end_pos:
                            term_end_pos = pos

            if term_end_pos > 0:
                # Found a definition starter - split there
                term_raw = main_part[:term_end_pos].strip()
                definition = main_part[term_end_pos:].strip()
            else:
                # No definition starter found
                # Try to split at first comma (common pattern: term, definition)
                comma_pos = main_part.find("，")
                if comma_pos > 0 and comma_pos < 30:  # Reasonable term length
                    term_raw = main_part[:comma_pos].strip()
                    definition = main_part[comma_pos + 1 :].strip()
                else:
                    # Fallback: treat first clause as term
                    term_raw = main_part
                    definition = ""

            # Clean up term
            # Remove common suffixes that are part of definition, not term
            # E.g., "B1最佳买点" -> "B1" (最佳买点 is description, not term name)
            # E.g., "白线（短期趋势线）" -> keep as is (parenthetical is part of term)

            # First, remove descriptive suffixes after quotes or colons
            # E.g., "特扑"突破"的谐音" -> "特扑"
            # E.g., "补票战法/补票上车：错过初始买点" -> "补票战法/补票上车"
            desc_suffix_pattern = re.match(r'^([^"：]+(?:"[^"]*")?[^"：]*?)([""].*的.*?$|：.*$)', term_raw)
            if desc_suffix_pattern:
                term_raw = desc_suffix_pattern.group(1).strip()
                suffix = desc_suffix_pattern.group(2)
                definition = suffix + ("，" if definition else "") + definition

            # Pattern: Look for English/number prefix before Chinese description
            # E.g., "B1最佳买点" -> "B1", "B2次级买点" -> "B2", "S1/S2/S3卖出信号" -> "S1/S2/S3"
            term_pattern = re.match(r"^([A-Z]\d+(?:/[A-Z]\d+)*)", term_raw)
            if term_pattern:
                # Found pattern like "B1" or "S1/S2/S3" - extract just that
                actual_term = term_pattern.group(1)
                # Rest becomes part of definition
                rest = term_raw[len(actual_term) :].strip()
                if rest:
                    definition = rest + ("，" if definition else "") + definition
            else:
                # For pure Chinese terms or terms with parentheses/slashes
                # Remove trailing descriptive words

                # Handle terms with parentheses: "白线（短期趋势线）"
                # Keep the full term with parentheses
                paren_pattern = re.match(r"^([^（]+(?:（[^）]+）)?)", term_raw)
                if paren_pattern:
                    potential_term = paren_pattern.group(1)
                    # Check if there's more text after (which would be definition)
                    if len(potential_term) < len(term_raw):
                        actual_term = potential_term
                        rest = term_raw[len(potential_term) :].strip()
                        if rest:
                            definition = rest + ("，" if definition else "") + definition
                    else:
                        actual_term = potential_term
                else:
                    actual_term = term_raw

            # Remove trailing punctuation
            actual_term = re.sub(r"[，。：；]+$", "", actual_term)

            # Clean definition
            definition = definition.lstrip("，。：；")
            definition = re.sub(r"。$", "", definition)

            return {
                "term": actual_term,
                "definition": definition,
                "supplementary": supplementary,
            }

        return None

    def _extract_aliases(self, term: str, definition: str) -> List[str]:
        """Extract aliases from term or definition."""
        aliases = []

        # Check if term contains aliases (e.g., "白线（短期趋势线）")
        bracket_match = re.findall(r"（([^）]+)）|\\(([^\\)]+)\\)", term + definition)
        for match in bracket_match:
            alias = match[0] or match[1]
            if alias and len(alias) < 20:  # Reasonable length for alias
                aliases.append(alias.strip())

        # Check if definition mentions "又称"
        also_known = re.findall(r"又称[\"""']?([^\"""\s，。]+)", definition)
        aliases.extend(also_known)

        return list(set(aliases))  # Remove duplicates

    def get_definition(self, term: str) -> str | None:
        """
        Get definition for a slang term.

        Args:
            term: Slang term to lookup

        Returns:
            Definition string or None if not found
        """
        if term in self.mappings:
            mapping = self.mappings[term]
            definition = mapping["definition"]
            if mapping["supplementary"]:
                return f"{definition}（{mapping['supplementary']}）"
            return definition

        # Try fuzzy match (check if term is substring of any key)
        for key in self.mappings:
            if term in key or key in term:
                return self.get_definition(key)

        return None

    def get_category_terms(self, category: str) -> List[str]:
        """Get all terms in a category."""
        return self.categories.get(category, [])

    def get_relevant_terms(self, context: str, max_terms: int = 10) -> List[Dict]:
        """
        Get relevant slang terms based on context.

        Args:
            context: Text context (e.g., user query or document content)
            max_terms: Maximum number of terms to return

        Returns:
            List of {term, definition, category} dicts
        """
        relevant = []

        for term, mapping in self.mappings.items():
            # Check if term appears in context
            if term in context:
                relevant.append(
                    {
                        "term": term,
                        "definition": mapping["definition"],
                        "category": mapping["category"],
                    }
                )

            # Also check aliases
            for alias in mapping.get("aliases", []):
                if alias in context and len(relevant) < max_terms:
                    relevant.append(
                        {
                            "term": f"{term}（{alias}）",
                            "definition": mapping["definition"],
                            "category": mapping["category"],
                        }
                    )

        return relevant[:max_terms]

    def build_glossary(self, terms: List[str] = None) -> str:
        """
        Build a glossary section for LLM prompt.

        Args:
            terms: Specific terms to include (None = all terms)

        Returns:
            Formatted glossary string
        """
        if terms is None:
            terms = list(self.mappings.keys())

        glossary_lines = ["## 交易术语词汇表"]

        # Group by category
        for category in self.categories:
            category_terms = [t for t in terms if t in self.categories[category]]
            if not category_terms:
                continue

            glossary_lines.append(f"\n### {category}")
            for term in category_terms:
                mapping = self.mappings[term]
                glossary_lines.append(
                    f"- **{term}**: {mapping['definition']}"
                )

        return "\n".join(glossary_lines)
