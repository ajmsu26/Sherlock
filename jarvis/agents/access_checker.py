import time
import requests
from models.article import Article
from utils.unpaywall_client import UnpaywallClient
from config import Config


class AccessChecker:
    """Stage 4: Check which articles are accessible for download or have abstracts."""

    def __init__(self):
        self.unpaywall = UnpaywallClient()
        self.elsevier_headers = {
            "X-ELS-APIKey": Config.ELSEVIER_API_KEY,
            "Accept": "application/pdf",
        }
        if Config.ELSEVIER_INST_TOKEN:
            self.elsevier_headers["X-ELS-Insttoken"] = Config.ELSEVIER_INST_TOKEN

    def check_all(self, articles: list[Article]) -> list[Article]:
        """
        Check accessibility for each article.

        Three levels of access:
        1. Full PDF available (open access or institutional) -> best
        2. Abstract available -> still usable for citations
        3. Nothing -> skip
        """
        pdf_accessible = 0
        abstract_only = 0

        for i, article in enumerate(articles):
            if i % 10 == 0:
                print(f"  Checking access: {i}/{len(articles)}...")

            # Already accessible from Semantic Scholar with PDF
            if article.is_accessible and article.pdf_url:
                pdf_accessible += 1
                continue

            # Check Unpaywall for open access PDF
            if article.doi:
                try:
                    oa_info = self.unpaywall.check_access(article.doi)
                    if oa_info["is_oa"] and oa_info["pdf_url"]:
                        article.pdf_url = oa_info["pdf_url"]
                        article.is_accessible = True
                        pdf_accessible += 1
                        time.sleep(0.1)
                        continue
                    time.sleep(0.1)
                except Exception:
                    pass

            # For Elsevier articles, try to verify actual PDF access
            if article.doi and article.source in ("scopus", "sciencedirect"):
                if Config.ELSEVIER_INST_TOKEN:
                    # With inst token, Elsevier full-text should work
                    elsevier_url = f"{Config.ELSEVIER_ARTICLE_URL}{article.doi}"
                    article.pdf_url = elsevier_url
                    article.is_accessible = True
                    pdf_accessible += 1
                    continue
                else:
                    # Without inst token, verify with a HEAD request
                    if self._verify_elsevier_access(article.doi):
                        elsevier_url = f"{Config.ELSEVIER_ARTICLE_URL}{article.doi}"
                        article.pdf_url = elsevier_url
                        article.is_accessible = True
                        pdf_accessible += 1
                        continue

            # If we have an abstract, the article is still usable for citation
            if article.abstract and len(article.abstract) > 50:
                article.is_accessible = True  # Accessible via abstract
                abstract_only += 1

        print(
            f"  Access check complete: {pdf_accessible} with PDF, "
            f"{abstract_only} with abstract only, "
            f"{len(articles) - pdf_accessible - abstract_only} unavailable"
        )

        return articles

    def _verify_elsevier_access(self, doi: str) -> bool:
        """Actually check if we can access the Elsevier full text."""
        url = f"{Config.ELSEVIER_ARTICLE_URL}{doi}"
        try:
            response = requests.head(
                url, headers=self.elsevier_headers, timeout=10, allow_redirects=True
            )
            # 200 = accessible, 401/403 = not accessible
            return response.status_code == 200
        except Exception:
            return False
