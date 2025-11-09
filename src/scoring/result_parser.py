"""LLM response parsing for stock scoring results."""

import re
from uuid import UUID

from src.models.score import ScoreResult
from src.utils.exceptions import ParseError, ValidationError
from src.utils.logging import LoggerMixin


class ResultParser(LoggerMixin):
    """Parser for extracting structured data from LLM responses."""

    def parse_llm_response(
        self,
        raw_response: str,
        ticker: str,
        model_used: str,
        request_id: UUID,
        response_time_ms: int,
        tokens_used: int = None,
    ) -> ScoreResult:
        """
        Extract structured data from raw LLM text response.

        Args:
            raw_response: Raw text from LLM
            ticker: Stock ticker
            model_used: Which LLM generated this
            request_id: Parent request UUID
            response_time_ms: API latency
            tokens_used: Token count if available

        Returns:
            Parsed and validated ScoreResult

        Raises:
            ParseError: Response doesn't match expected format
            ValidationError: Score out of range or missing fields
        """
        try:
            # Extract score
            score = self._extract_score(raw_response)

            # Extract reasoning
            reasoning = self._extract_section(raw_response, "REASONING")

            # Extract strengths and concerns
            strengths = self._extract_bullet_list(raw_response, "STRENGTHS")
            concerns = self._extract_bullet_list(raw_response, "CONCERNS")

            # Find knowledge references (simple keyword matching)
            knowledge_refs = self._find_knowledge_references(reasoning)

            # Create result
            result = ScoreResult(
                request_id=request_id,
                ticker=ticker,
                model_used=model_used,
                score=score,
                reasoning=reasoning,
                strengths=strengths,
                concerns=concerns,
                knowledge_refs=knowledge_refs,
                llm_response_time_ms=response_time_ms,
                tokens_used=tokens_used,
                raw_response=raw_response,
            )

            self.logger.debug(
                f"Parsed response for {ticker}: score={score}, "
                f"{len(strengths)} strengths, {len(concerns)} concerns"
            )

            return result

        except (ParseError, ValidationError):
            raise
        except Exception as e:
            self.logger.error(f"Failed to parse LLM response: {e}")
            raise ParseError(f"Failed to parse LLM response: {e}")

    def _extract_score(self, text: str) -> int:
        """
        Extract score from response.

        Expected format: "SCORE: 85" or "SCORE: 85.5"

        Args:
            text: Response text

        Returns:
            Score as integer (0-100)

        Raises:
            ParseError: If score not found
            ValidationError: If score out of range
        """
        # Look for "SCORE: <number>"
        pattern = r"SCORE:\s*(\d+(?:\.\d+)?)"
        match = re.search(pattern, text, re.IGNORECASE)

        if not match:
            raise ParseError("Could not find 'SCORE:' in response")

        try:
            score_value = float(match.group(1))
            score_int = int(round(score_value))

            if not (0 <= score_int <= 100):
                raise ValidationError(f"Score {score_int} is out of range (0-100)")

            return score_int

        except ValueError as e:
            raise ParseError(f"Invalid score format: {e}")

    def _extract_section(self, text: str, section_name: str) -> str:
        """
        Extract a named section from response.

        Expected format:
        SECTION_NAME: content here
        can span multiple lines
        until next section

        Args:
            text: Response text
            section_name: Name of section (e.g., "REASONING")

        Returns:
            Section content

        Raises:
            ParseError: If section not found
        """
        # Pattern: SECTION_NAME: ... until next section or end
        pattern = rf"{section_name}:\s*(.*?)(?=\n[A-Z]+:|$)"
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)

        if not match:
            raise ParseError(f"Could not find '{section_name}:' section in response")

        content = match.group(1).strip()

        if not content:
            raise ParseError(f"'{section_name}' section is empty")

        if len(content) < 50:
            self.logger.warning(f"{section_name} section is very short ({len(content)} chars)")

        return content

    def _extract_bullet_list(self, text: str, section_name: str) -> list[str]:
        """
        Extract bullet points from a section.

        Expected format:
        SECTION_NAME:
        - Item 1
        - Item 2

        Args:
            text: Response text
            section_name: Name of section

        Returns:
            List of bullet points (without the '-' prefix)
        """
        try:
            # Find the section
            pattern = rf"{section_name}:\s*(.*?)(?=\n[A-Z]+:|$)"
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)

            if not match:
                self.logger.warning(f"Could not find '{section_name}' section")
                return []

            section_content = match.group(1)

            # Extract bullet points
            bullet_pattern = r"^[\s]*[-•*]\s*(.+)$"
            bullets = []

            for line in section_content.split("\n"):
                bullet_match = re.match(bullet_pattern, line.strip())
                if bullet_match:
                    bullet_text = bullet_match.group(1).strip()
                    if bullet_text:
                        bullets.append(bullet_text)

            return bullets

        except Exception as e:
            self.logger.warning(f"Failed to extract {section_name} bullets: {e}")
            return []

    def _find_knowledge_references(self, reasoning: str) -> list[str]:
        """
        Find references to knowledge principles in reasoning.

        This is a simple keyword-based approach. Looks for phrases like:
        - "based on", "according to", "aligns with", "contradicts"
        - "principle", "criteria", "strategy", "approach"

        Args:
            reasoning: Reasoning text

        Returns:
            List of potential principle references
        """
        references = []

        # Keywords that suggest principle references
        ref_patterns = [
            r"based on ([^,.]+)",
            r"according to ([^,.]+)",
            r"aligns? with ([^,.]+)",
            r"contradicts? ([^,.]+)",
            r"meets? the ([^,.]+criteria)",
            r"following the ([^,.]+principle)",
        ]

        for pattern in ref_patterns:
            matches = re.findall(pattern, reasoning, re.IGNORECASE)
            references.extend([m.strip() for m in matches if m.strip()])

        # Deduplicate and limit
        unique_refs = list(dict.fromkeys(references))[:10]

        return unique_refs
