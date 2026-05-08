from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Article:
    """Represents a research article throughout the pipeline."""

    title: str
    authors: list[str] = field(default_factory=list)
    year: Optional[int] = None
    doi: Optional[str] = None
    abstract: Optional[str] = None
    journal: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    url: Optional[str] = None
    pdf_url: Optional[str] = None
    citation_count: Optional[int] = None

    # Pipeline metadata
    source: str = ""  # "scopus", "sciencedirect", "semantic_scholar"
    is_accessible: bool = False
    is_downloaded: bool = False
    pdf_path: Optional[str] = None
    full_text: Optional[str] = None

    # For citation numbering
    citation_key: Optional[str] = None
    ref_number: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "doi": self.doi,
            "abstract": self.abstract,
            "journal": self.journal,
            "source": self.source,
            "is_accessible": self.is_accessible,
            "is_downloaded": self.is_downloaded,
            "citation_count": self.citation_count,
        }

    def format_ieee(self, ref_num: int) -> str:
        """Format this article as an IEEE reference."""
        authors_str = self._format_authors_ieee()
        title = f'"{self.title}"'
        journal = f"*{self.journal}*" if self.journal else ""
        vol = f"vol. {self.volume}" if self.volume else ""
        no = f"no. {self.issue}" if self.issue else ""
        pp = f"pp. {self.pages}" if self.pages else ""
        year = str(self.year) if self.year else ""
        doi_str = f"doi: {self.doi}" if self.doi else ""

        parts = [p for p in [authors_str, title, journal, vol, no, pp, year, doi_str] if p]
        return f"[{ref_num}] " + ", ".join(parts) + "."

    def format_apa(self) -> str:
        """Format this article as an APA reference."""
        authors_str = self._format_authors_apa()
        year = f"({self.year})" if self.year else "(n.d.)"
        title = self.title
        journal = f"*{self.journal}*" if self.journal else ""
        vol_issue = ""
        if self.volume:
            vol_issue = f"*{self.volume}*"
            if self.issue:
                vol_issue += f"({self.issue})"
        pages = self.pages or ""
        doi_str = f"https://doi.org/{self.doi}" if self.doi else ""

        parts = [p for p in [authors_str, year, title, journal, vol_issue, pages, doi_str] if p]
        return ". ".join(parts) + "."

    def inline_cite_ieee(self) -> str:
        """Return IEEE inline citation like [1]."""
        return f"[{self.ref_number}]" if self.ref_number else "[?]"

    def inline_cite_apa(self) -> str:
        """Return APA inline citation like (Smith et al., 2023)."""
        if not self.authors:
            return f"(Unknown, {self.year or 'n.d.'})"
        last_name = self.authors[0].split()[-1] if self.authors[0] else "Unknown"
        if len(self.authors) == 1:
            return f"({last_name}, {self.year or 'n.d.'})"
        elif len(self.authors) == 2:
            last2 = self.authors[1].split()[-1]
            return f"({last_name} & {last2}, {self.year or 'n.d.'})"
        else:
            return f"({last_name} et al., {self.year or 'n.d.'})"

    def _format_authors_ieee(self) -> str:
        if not self.authors:
            return ""
        formatted = []
        for a in self.authors[:6]:  # IEEE limits to 6
            parts = a.strip().split()
            if len(parts) >= 2:
                initials = " ".join(p[0] + "." for p in parts[:-1])
                formatted.append(f"{initials} {parts[-1]}")
            else:
                formatted.append(a)
        result = ", ".join(formatted)
        if len(self.authors) > 6:
            result += " et al."
        return result

    def _format_authors_apa(self) -> str:
        if not self.authors:
            return ""
        formatted = []
        for a in self.authors[:20]:
            parts = a.strip().split()
            if len(parts) >= 2:
                last = parts[-1]
                initials = " ".join(p[0] + "." for p in parts[:-1])
                formatted.append(f"{last}, {initials}")
            else:
                formatted.append(a)
        if len(formatted) == 1:
            return formatted[0]
        elif len(formatted) == 2:
            return f"{formatted[0]}, & {formatted[1]}"
        else:
            return ", ".join(formatted[:-1]) + f", & {formatted[-1]}"

    def has_content(self) -> bool:
        """Check if we have readable content (full text or abstract)."""
        return bool(self.full_text) or bool(self.abstract)

    def get_readable_content(self) -> str:
        """Return the best available content for this article."""
        if self.full_text:
            # Truncate very long texts to avoid token limits
            return self.full_text[:15000]
        elif self.abstract:
            return self.abstract
        return ""
