import time
import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from config import Config
from models.article import Article


class ScopusClient:
    """Search Scopus via the Elsevier API with abstract fetching."""

    def __init__(self):
        self.headers = {
            "X-ELS-APIKey": Config.ELSEVIER_API_KEY,
            "Accept": "application/json",
        }
        if Config.ELSEVIER_INST_TOKEN:
            self.headers["X-ELS-Insttoken"] = Config.ELSEVIER_INST_TOKEN

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=10))
    def search(self, boolean_query: str, count: int = 35) -> list[Article]:
        """
        Search Scopus using a Boolean query string.
        Also fetches abstracts for each article found.
        """
        params = {
            "query": boolean_query,
            "count": count,
            "sort": "relevancy",
            "field": "dc:title,dc:creator,prism:coverDate,prism:doi,"
                     "dc:description,prism:publicationName,prism:volume,"
                     "prism:issueIdentifier,prism:pageRange,citedby-count,"
                     "dc:identifier",
        }

        response = requests.get(
            Config.SCOPUS_SEARCH_URL, headers=self.headers, params=params, timeout=30
        )
        response.raise_for_status()
        data = response.json()

        results = data.get("search-results", {}).get("entry", [])
        articles = []

        for entry in results:
            if entry.get("error"):
                continue

            authors = []
            creator = entry.get("dc:creator", "")
            if creator:
                authors = [creator]

            year = None
            cover_date = entry.get("prism:coverDate", "")
            if cover_date:
                try:
                    year = int(cover_date[:4])
                except (ValueError, IndexError):
                    pass

            # Get Scopus ID for abstract fetching
            scopus_id = entry.get("dc:identifier", "")
            if scopus_id.startswith("SCOPUS_ID:"):
                scopus_id = scopus_id.replace("SCOPUS_ID:", "")

            article = Article(
                title=entry.get("dc:title", "Untitled"),
                authors=authors,
                year=year,
                doi=entry.get("prism:doi"),
                abstract=entry.get("dc:description"),  # Often empty in search
                journal=entry.get("prism:publicationName"),
                volume=entry.get("prism:volume"),
                issue=entry.get("prism:issueIdentifier"),
                pages=entry.get("prism:pageRange"),
                citation_count=int(entry.get("citedby-count", 0) or 0),
                source="scopus",
            )

            # Store scopus_id for abstract fetching
            article._scopus_id = scopus_id
            articles.append(article)

        # Now fetch abstracts for articles that don't have them
        print(f"  Fetching abstracts for {len(articles)} articles...")
        self._fetch_abstracts(articles)

        return articles

    def _fetch_abstracts(self, articles: list[Article]):
        """Fetch abstracts for articles that don't have them."""
        fetched = 0
        for i, article in enumerate(articles):
            if article.abstract and len(article.abstract) > 50:
                fetched += 1
                continue  # Already has abstract

            # Try fetching by DOI first
            if article.doi:
                abstract = self._get_abstract_by_doi(article.doi)
                if abstract:
                    article.abstract = abstract
                    fetched += 1
                    time.sleep(0.5)  # Rate limit
                    continue

            # Try fetching by Scopus ID
            scopus_id = getattr(article, '_scopus_id', None)
            if scopus_id:
                abstract = self._get_abstract_by_scopus_id(scopus_id)
                if abstract:
                    article.abstract = abstract
                    fetched += 1
                    time.sleep(0.5)

        print(f"  Abstracts available: {fetched}/{len(articles)}")

    def _get_abstract_by_doi(self, doi: str) -> str | None:
        """Fetch abstract for a specific article by DOI."""
        url = f"https://api.elsevier.com/content/abstract/doi/{doi}"
        try:
            response = requests.get(
                url, headers=self.headers, timeout=15
            )
            if response.status_code != 200:
                return None
            data = response.json()
            core = data.get("abstracts-retrieval-response", {}).get("coredata", {})
            return core.get("dc:description")
        except Exception:
            return None

    def _get_abstract_by_scopus_id(self, scopus_id: str) -> str | None:
        """Fetch abstract by Scopus ID."""
        url = f"https://api.elsevier.com/content/abstract/scopus_id/{scopus_id}"
        try:
            response = requests.get(
                url, headers=self.headers, timeout=15
            )
            if response.status_code != 200:
                return None
            data = response.json()
            core = data.get("abstracts-retrieval-response", {}).get("coredata", {})
            return core.get("dc:description")
        except Exception:
            return None
