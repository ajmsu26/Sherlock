from rapidfuzz import fuzz
from models.article import Article
from config import Config


class Deduplicator:
    """Stage 3: Remove duplicate articles across search results."""

    def __init__(self, threshold: int = None):
        self.threshold = threshold or Config.FUZZY_MATCH_THRESHOLD

    def deduplicate(self, search_results: dict) -> list[Article]:
        """
        Merge and deduplicate articles from both Scopus searches.

        Uses:
        1. Exact DOI match
        2. Fuzzy title similarity (>85%) for articles without matching DOIs
        """
        # Combine all articles from all result keys
        all_articles = []
        for key, articles in search_results.items():
            if key == "errors":
                continue
            if isinstance(articles, list):
                all_articles.extend(articles)

        if not all_articles:
            return []

        unique: list[Article] = []
        seen_dois: set[str] = set()
        duplicates_removed = 0

        for article in all_articles:
            # Strategy 1: DOI match
            if article.doi:
                doi_normalized = article.doi.lower().strip()
                if doi_normalized in seen_dois:
                    duplicates_removed += 1
                    self._merge_into_existing(unique, article, doi_normalized)
                    continue
                seen_dois.add(doi_normalized)

            # Strategy 2: Fuzzy title match
            is_duplicate = False
            for existing in unique:
                similarity = fuzz.ratio(
                    article.title.lower().strip(),
                    existing.title.lower().strip(),
                )
                if similarity >= self.threshold:
                    is_duplicate = True
                    duplicates_removed += 1
                    self._merge_metadata(existing, article)
                    break

            if not is_duplicate:
                unique.append(article)

        print(f"  Deduplication: {len(all_articles)} → {len(unique)} articles "
              f"({duplicates_removed} duplicates removed)")

        return unique

    def _merge_into_existing(
        self, unique_list: list[Article], new_article: Article, doi: str
    ):
        for existing in unique_list:
            if existing.doi and existing.doi.lower().strip() == doi:
                self._merge_metadata(existing, new_article)
                break

    def _merge_metadata(self, target: Article, source: Article):
        if not target.abstract and source.abstract:
            target.abstract = source.abstract
        if not target.authors and source.authors:
            target.authors = source.authors
        if len(source.authors) > len(target.authors):
            target.authors = source.authors
        if not target.year and source.year:
            target.year = source.year
        if not target.journal and source.journal:
            target.journal = source.journal
        if not target.doi and source.doi:
            target.doi = source.doi
        if not target.pdf_url and source.pdf_url:
            target.pdf_url = source.pdf_url
            target.is_accessible = True
        if not target.volume and source.volume:
            target.volume = source.volume
        if not target.issue and source.issue:
            target.issue = source.issue
        if not target.pages and source.pages:
            target.pages = source.pages
        if source.citation_count and (
            not target.citation_count or source.citation_count > target.citation_count
        ):
            target.citation_count = source.citation_count
