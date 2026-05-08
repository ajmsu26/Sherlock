import os
import re
import time
import requests
from models.article import Article
from utils.pdf_extractor import PDFExtractor
from config import Config


class Downloader:
    """Stage 5: Download accessible articles and extract text."""

    def __init__(self):
        self.pdf_dir = Config.PDF_DIR
        os.makedirs(self.pdf_dir, exist_ok=True)
        self.extractor = PDFExtractor()
        self.elsevier_headers = {
            "X-ELS-APIKey": Config.ELSEVIER_API_KEY,
            "Accept": "application/pdf",
        }
        if Config.ELSEVIER_INST_TOKEN:
            self.elsevier_headers["X-ELS-Insttoken"] = Config.ELSEVIER_INST_TOKEN

    def download_all(self, articles: list[Article]) -> list[Article]:
        """Download PDFs where possible and ensure abstract-only articles are counted."""
        downloaded = 0
        text_extracted = 0

        # Articles with actual PDF URLs to try downloading
        with_pdf_url = [a for a in articles if a.pdf_url]
        print(f"  Attempting to download {len(with_pdf_url)} articles with PDF links...")

        for i, article in enumerate(with_pdf_url):
            if i % 5 == 0 and i > 0:
                print(f"  Downloaded {i}/{len(with_pdf_url)}...")

            try:
                pdf_path = self._download_pdf(article)
                if pdf_path:
                    article.pdf_path = pdf_path
                    article.is_downloaded = True
                    downloaded += 1

                    # Extract text
                    text = self.extractor.extract_text(pdf_path)
                    if text and len(text) > 100:
                        article.full_text = text
                        text_extracted += 1

                time.sleep(0.5)

            except Exception as e:
                print(f"  Warning: Failed to download '{article.title[:50]}': {e}")
                continue

        # Count articles with abstracts as having content too
        abstract_only = 0
        for article in articles:
            if not article.full_text and article.abstract and len(article.abstract) > 50:
                abstract_only += 1

        total_with_content = text_extracted + abstract_only

        print(
            f"  Download complete: {downloaded} PDFs downloaded, "
            f"{text_extracted} full texts extracted"
        )
        print(
            f"  {abstract_only} additional articles usable via abstracts"
        )
        print(
            f"  Total articles with readable content: {total_with_content}"
        )

        return articles

    def _download_pdf(self, article: Article) -> str | None:
        """Download a single PDF and return the local path."""
        if not article.pdf_url:
            return None

        # Generate safe filename
        safe_title = re.sub(r'[^\w\s-]', '', article.title[:60]).strip()
        safe_title = re.sub(r'\s+', '_', safe_title)
        filename = f"{safe_title}.pdf"
        filepath = os.path.join(self.pdf_dir, filename)

        # Skip if already downloaded
        if os.path.exists(filepath) and os.path.getsize(filepath) > 1000:
            return filepath

        # Use appropriate headers for Elsevier
        headers = {}
        if "elsevier.com" in article.pdf_url or "api.elsevier.com" in article.pdf_url:
            headers = self.elsevier_headers.copy()
        else:
            headers = {
                "User-Agent": "Jarvis Research Agent (academic use; contact@msstate.edu)"
            }

        try:
            response = requests.get(
                article.pdf_url, headers=headers, timeout=30, stream=True
            )
            response.raise_for_status()

            # Verify it's actually a PDF
            content_type = response.headers.get("content-type", "")
            if "pdf" not in content_type and "octet-stream" not in content_type:
                return None

            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            # Verify file size
            if os.path.getsize(filepath) < 1000:
                os.remove(filepath)
                return None

            return filepath

        except Exception:
            if os.path.exists(filepath):
                os.remove(filepath)
            return None
