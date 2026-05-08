import json
from models.article import Article
from utils.claude_client import ClaudeClient
from utils.humanizer import Humanizer
from config import Config


class LiteratureReviewWriter:
    """Stage 6: Write the literature review using Claude with humanizer."""

    def __init__(self, claude_client: ClaudeClient, citation_format: str = "ieee"):
        self.claude = claude_client
        self.humanizer = Humanizer(claude_client)
        self.citation_format = citation_format.lower()
        self.min_citations = Config.MIN_CITATIONS
        self.max_citations = Config.MAX_CITATIONS

    def write_review(self, topic: str, articles: list[Article]) -> dict:
        """
        Write a complete literature review citing 20-25 articles.
        """
        # Filter to articles with ANY readable content (full text OR abstract)
        usable = [a for a in articles if a.has_content()]

        if not usable:
            return {
                "title": f"Literature Review: {topic}",
                "sections": [
                    {
                        "heading": "Error",
                        "content": "No accessible articles found for this topic.",
                    }
                ],
                "articles_used": [],
            }

        # Select the best 20-25 articles for citation
        selected = self._select_best_articles(usable)

        print(f"  Selected {len(selected)} articles for citation (target: {self.min_citations}-{self.max_citations})")

        # Assign reference numbers
        for i, article in enumerate(selected, 1):
            article.ref_number = i

        # Build article summaries for Claude's context
        article_context = self._build_article_context(selected)

        # Generate outline
        outline = self._generate_outline(topic, article_context, len(selected))

        # Verify all articles are distributed across sections
        outline = self._ensure_full_coverage(outline, len(selected))

        # Write each section
        sections = []
        for section_info in outline:
            heading = section_info["heading"]
            description = section_info.get("description", "")
            relevant_refs = section_info.get("relevant_articles", [])

            print(f"  Writing section: {heading} (citing {len(relevant_refs)} articles)...")

            section_context = self._get_section_context(selected, relevant_refs)

            raw_content = self._write_section(
                topic, heading, description, section_context, len(selected)
            )

            # Apply humanizer
            print(f"  Humanizing section: {heading}...")
            humanized_content = self.humanizer.humanize(raw_content)

            sections.append({"heading": heading, "content": humanized_content})

        return {
            "title": f"Literature Review: {topic}",
            "sections": sections,
            "articles_used": selected,
        }

    def _select_best_articles(self, usable: list[Article]) -> list[Article]:
        """
        Select 20-25 best articles from the usable pool.

        Priority:
        1. Articles with full text (downloaded PDFs)
        2. Articles with longer/richer abstracts
        3. Higher citation counts
        4. More recent articles
        """
        def article_score(a: Article) -> tuple:
            has_full_text = 1 if a.full_text else 0
            abstract_quality = min(len(a.abstract) / 200, 5) if a.abstract else 0
            citations = min((a.citation_count or 0) / 10, 10)
            recency = (a.year - 2000) / 25 if a.year and a.year > 2000 else 0
            return (has_full_text, abstract_quality, citations, recency)

        ranked = sorted(usable, key=article_score, reverse=True)

        # Take between min and max
        target = min(self.max_citations, len(ranked))
        target = max(self.min_citations, target)
        target = min(target, len(ranked))

        return ranked[:target]

    def _build_article_context(self, articles: list[Article]) -> str:
        """Build a compact summary of all articles for Claude's context."""
        parts = []
        for a in articles:
            cite = a.inline_cite_ieee() if self.citation_format == "ieee" else a.inline_cite_apa()
            content = a.get_readable_content()

            # Give more space to full-text, less to abstract-only
            max_len = 3000 if a.full_text else 1200

            if len(content) > max_len:
                content = content[:max_len] + "..."

            content_type = "Full text" if a.full_text else "Abstract only"

            parts.append(
                f"--- Article {cite} ---\n"
                f"Title: {a.title}\n"
                f"Authors: {', '.join(a.authors[:3])}\n"
                f"Year: {a.year}\n"
                f"Journal: {a.journal}\n"
                f"Content type: {content_type}\n"
                f"Content:\n{content}\n"
            )

        return "\n".join(parts)

    def _generate_outline(self, topic: str, article_context: str, num_articles: int) -> list[dict]:
        """Generate a structured outline distributing all articles."""
        truncated_context = article_context[:15000]

        prompt = f"""Generate a structured outline for a literature review on: {topic}

You have {num_articles} articles to cite, numbered [1] through [{num_articles}].

CRITICAL REQUIREMENTS:
- Create 6-8 thematic sections (including Introduction and Conclusion)
- EVERY article from [1] to [{num_articles}] must appear in at least one section
- Each body section should cite 4-7 articles
- Group articles by themes, methodologies, or findings
- Introduction cites 3-4 articles for context
- Conclusion cites no specific articles (synthesizes all)

Based on these articles:
{truncated_context}

Respond ONLY in valid JSON (no markdown backticks):
[
    {{"heading": "Introduction", "description": "Overview of the field and scope of review", "relevant_articles": [1, 2, 3, 4]}},
    {{"heading": "Theme 1 Title", "description": "What this section covers", "relevant_articles": [2, 5, 7, 8, 11]}},
    {{"heading": "Theme 2 Title", "description": "What this section covers", "relevant_articles": [3, 6, 9, 12, 14]}},
    {{"heading": "Theme 3 Title", "description": "What this section covers", "relevant_articles": [4, 10, 13, 15, 17]}},
    {{"heading": "Theme 4 Title", "description": "What this section covers", "relevant_articles": [1, 8, 16, 18, 19]}},
    {{"heading": "Research Gaps and Future Directions", "description": "Identified gaps and opportunities", "relevant_articles": [5, 11, 14, 20]}},
    {{"heading": "Conclusion", "description": "Synthesis of key findings", "relevant_articles": []}}
]"""

        system = (
            "You are an academic researcher structuring a literature review. "
            "Return ONLY valid JSON array. No markdown, no backticks. "
            "Every single article number must appear in at least one section."
        )

        response = self.claude.generate(prompt=prompt, system=system, max_tokens=2048)
        text = response.strip().replace("```json", "").replace("```", "").strip()

        try:
            outline = json.loads(text)
        except json.JSONDecodeError:
            outline = self._fallback_outline(num_articles)

        return outline

    def _fallback_outline(self, n: int) -> list[dict]:
        """Generate a fallback outline that distributes all n articles."""
        # Split articles into roughly equal groups
        chunk = max(1, n // 5)
        return [
            {"heading": "Introduction", "description": "Overview and scope",
             "relevant_articles": list(range(1, min(chunk + 1, n + 1)))},
            {"heading": "Foundational Concepts and Early Work", "description": "Background",
             "relevant_articles": list(range(1, min(chunk * 2 + 1, n + 1)))},
            {"heading": "Core Methodologies and Approaches", "description": "Methods",
             "relevant_articles": list(range(chunk + 1, min(chunk * 3 + 1, n + 1)))},
            {"heading": "Applications and Case Studies", "description": "Applications",
             "relevant_articles": list(range(chunk * 2 + 1, min(chunk * 4 + 1, n + 1)))},
            {"heading": "Comparative Analysis of Results", "description": "Comparison",
             "relevant_articles": list(range(chunk * 3 + 1, min(chunk * 5 + 1, n + 1)))},
            {"heading": "Emerging Trends and Recent Developments", "description": "Recent work",
             "relevant_articles": list(range(chunk * 4 + 1, n + 1))},
            {"heading": "Research Gaps and Future Directions", "description": "Gaps",
             "relevant_articles": list(range(1, n + 1, 3))},
            {"heading": "Conclusion", "description": "Summary", "relevant_articles": []},
        ]

    def _ensure_full_coverage(self, outline: list[dict], num_articles: int) -> list[dict]:
        """Make sure every article number appears in at least one section."""
        all_refs = set()
        for section in outline:
            all_refs.update(section.get("relevant_articles", []))

        missing = set(range(1, num_articles + 1)) - all_refs

        if missing:
            print(f"  Distributing {len(missing)} unassigned articles across sections...")
            # Distribute missing articles across body sections (skip intro and conclusion)
            body_sections = [s for s in outline if s.get("relevant_articles") is not None
                           and s["heading"] != "Conclusion"]
            if body_sections:
                missing_list = sorted(missing)
                for i, ref in enumerate(missing_list):
                    target_section = body_sections[i % len(body_sections)]
                    target_section["relevant_articles"].append(ref)

        return outline

    def _get_section_context(
        self, articles: list[Article], relevant_refs: list[int]
    ) -> str:
        """Get article content relevant to a specific section."""
        if not relevant_refs:
            relevant = articles
        else:
            relevant = [a for a in articles if a.ref_number in relevant_refs]
            if not relevant:
                relevant = articles

        parts = []
        for a in relevant:
            cite = a.inline_cite_ieee() if self.citation_format == "ieee" else a.inline_cite_apa()
            content = a.get_readable_content()
            if len(content) > 3000:
                content = content[:3000] + "..."
            parts.append(
                f"Article {cite} - {a.title} ({a.year}):\n"
                f"[{'Full text' if a.full_text else 'Abstract'}]\n"
                f"{content}\n"
            )

        return "\n".join(parts)

    def _write_section(
        self, topic: str, heading: str, description: str, article_context: str, total_articles: int
    ) -> str:
        """Write a single section of the literature review."""
        cite_instruction = (
            "Use IEEE citation format: [1], [2], [3] etc."
            if self.citation_format == "ieee"
            else "Use APA citation format: (Author, Year) etc."
        )

        prompt = f"""Write the "{heading}" section of a literature review on: {topic}

Section purpose: {description}

{cite_instruction}

MANDATORY CITATION RULES:
- You MUST cite EVERY article listed below. No exceptions.
- Each paragraph needs at least 2-3 inline citations.
- Reference specific findings, data, methods, or conclusions from each article.
- For abstract-only articles, cite the main finding or contribution described.
- Compare and contrast findings between articles where possible.
- Do NOT just list articles one after another — weave them together thematically.

Articles for this section:
{article_context}

Writing requirements:
- Write 3-5 substantial paragraphs of academic prose
- Synthesize across articles — group related findings together
- Use specific data, percentages, numbers from the articles
- Write in third person, past tense for reporting findings
- Be critical and analytical: note agreements, contradictions, and gaps
- Every sentence that references an article's findings MUST have a citation
- Start paragraphs differently — vary your openings"""

        system = (
            "You are an expert academic writer producing a literature review section. "
            "Write clear, well-cited academic prose. You MUST cite every single article provided. "
            "Synthesize and compare across articles — do not just summarize each one individually. "
            "Each paragraph needs multiple citations woven into the discussion."
        )

        return self.claude.generate(prompt=prompt, system=system, max_tokens=4000)
