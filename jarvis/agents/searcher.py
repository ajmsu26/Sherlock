from models.article import Article
from utils.scopus_client import ScopusClient
from config import Config


class Searcher:
    """Stage 2: Dual Scopus search for maximum coverage."""

    def __init__(self):
        self.scopus = ScopusClient()

    def search_all(self, search_params: dict) -> dict:
        """
        Execute two Scopus searches with different queries for broader coverage.

        Args:
            search_params: Output from KeywordGenerator with keys:
                - keywords: list of 10 keywords
                - scopus_query_primary: Main Boolean query
                - scopus_query_secondary: Alternate Boolean query

        Returns:
            Dict with results from each search.
        """
        primary_query = search_params["scopus_query_primary"]
        secondary_query = search_params["scopus_query_secondary"]

        results = {
            "scopus_primary": [],
            "scopus_secondary": [],
            "errors": [],
        }

        # Search 1: Primary query (broad, 35 results)
        print(f"  Scopus Search 1 (primary): {primary_query[:80]}...")
        try:
            results["scopus_primary"] = self.scopus.search(
                primary_query, count=Config.SCOPUS_PRIMARY_COUNT
            )
            print(f"  Found {len(results['scopus_primary'])} articles from primary search")
        except Exception as e:
            error_msg = f"Scopus primary search failed: {e}"
            print(f"  Warning: {error_msg}")
            results["errors"].append(error_msg)

        # Search 2: Secondary query (complementary, 20 results)
        print(f"  Scopus Search 2 (secondary): {secondary_query[:80]}...")
        try:
            results["scopus_secondary"] = self.scopus.search(
                secondary_query, count=Config.SCOPUS_SECONDARY_COUNT
            )
            print(f"  Found {len(results['scopus_secondary'])} articles from secondary search")
        except Exception as e:
            error_msg = f"Scopus secondary search failed: {e}"
            print(f"  Warning: {error_msg}")
            results["errors"].append(error_msg)

        total = len(results["scopus_primary"]) + len(results["scopus_secondary"])
        print(f"  Total articles found: {total}")

        return results
