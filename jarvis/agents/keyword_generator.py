import json
from utils.claude_client import ClaudeClient


class KeywordGenerator:
    """Stage 1: Generate search keywords and two Scopus Boolean queries."""

    def __init__(self, claude_client: ClaudeClient):
        self.claude = claude_client

    def generate(self, topic: str) -> dict:
        """
        Generate 10 keywords and TWO different Scopus Boolean queries
        for broader coverage.

        Returns:
            {
                "keywords": ["keyword1", ..., "keyword10"],
                "scopus_query_primary": "TITLE-ABS-KEY(...)",
                "scopus_query_secondary": "TITLE-ABS-KEY(...)"
            }
        """
        prompt = f"""You are an expert academic researcher. Given the following research topic, generate:

1. Exactly 10 specific academic search keywords/phrases for finding relevant literature. Include:
   - Core concept terms (3-4)
   - Methodology/technology terms (2-3)
   - Application/domain terms (2-3)
   - Related/adjacent terms (1-2)

2. TWO different Scopus Boolean search queries using TITLE-ABS-KEY():
   
   Query 1 (PRIMARY - broad): Combines the main concepts with OR/AND to cast a wide net.
   Should return ~35 highly relevant results.
   
   Query 2 (SECONDARY - complementary): Uses DIFFERENT keyword combinations, synonyms,
   or related angles that Query 1 might miss. Should catch papers the primary query missed.
   Do NOT just repeat the same terms — use alternate phrasing, related concepts, or
   narrower sub-topics.

TOPIC: {topic}

Respond in ONLY valid JSON with this exact structure (no markdown, no backticks):
{{
    "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6", "keyword7", "keyword8", "keyword9", "keyword10"],
    "scopus_query_primary": "TITLE-ABS-KEY(\\"term1\\" AND \\"term2\\" AND (\\"term3\\" OR \\"term4\\"))",
    "scopus_query_secondary": "TITLE-ABS-KEY(\\"alt_term1\\" AND (\\"alt_term2\\" OR \\"alt_term3\\"))"
}}"""

        system = (
            "You are an academic research keyword specialist. "
            "Return ONLY valid JSON. No markdown formatting, no backticks, no explanation."
        )

        response = self.claude.generate(prompt=prompt, system=system, max_tokens=1024)

        text = response.strip()
        text = text.replace("```json", "").replace("```", "").strip()

        try:
            result = json.loads(text)
        except json.JSONDecodeError:
            result = self._fallback_parse(topic)

        # Validate
        if "keywords" not in result or len(result["keywords"]) < 5:
            result = self._fallback_parse(topic)

        # Ensure both queries exist
        if "scopus_query_primary" not in result:
            result["scopus_query_primary"] = result.get("scopus_query", self._make_query(topic))
        if "scopus_query_secondary" not in result:
            result["scopus_query_secondary"] = self._make_secondary_query(result["keywords"])

        return result

    def _fallback_parse(self, topic: str) -> dict:
        words = topic.lower().split()
        keywords = []
        for w in words:
            if len(w) > 3:
                keywords.append(w)
        while len(keywords) < 10:
            keywords.append(f"{topic} research")

        return {
            "keywords": keywords[:10],
            "scopus_query_primary": self._make_query(topic),
            "scopus_query_secondary": self._make_secondary_query(keywords[:10]),
        }

    def _make_query(self, topic: str) -> str:
        words = [w for w in topic.split() if len(w) > 3]
        terms = " AND ".join(f'"{w}"' for w in words[:4])
        return f"TITLE-ABS-KEY({terms})"

    def _make_secondary_query(self, keywords: list[str]) -> str:
        # Use the last 5 keywords for an alternate search
        alt_terms = keywords[5:10] if len(keywords) >= 10 else keywords[-5:]
        parts = " OR ".join(f'"{k}"' for k in alt_terms[:3])
        return f"TITLE-ABS-KEY({parts})"
