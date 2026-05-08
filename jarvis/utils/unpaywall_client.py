import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from config import Config


class UnpaywallClient:
    """Check open access availability via Unpaywall."""

    def __init__(self):
        self.email = Config.UNPAYWALL_EMAIL

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=5))
    def check_access(self, doi: str) -> dict:
        """
        Check if an article is available as open access.

        Returns dict with keys:
            is_oa: bool
            pdf_url: str or None
            oa_status: str (gold, green, hybrid, bronze, closed)
        """
        if not doi:
            return {"is_oa": False, "pdf_url": None, "oa_status": "unknown"}

        url = f"{Config.UNPAYWALL_URL}{doi}"
        params = {"email": self.email}

        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 404:
                return {"is_oa": False, "pdf_url": None, "oa_status": "not_found"}
            response.raise_for_status()
            data = response.json()

            is_oa = data.get("is_oa", False)
            pdf_url = None
            oa_status = data.get("oa_status", "closed")

            # Get best open access location
            best_loc = data.get("best_oa_location") or {}
            pdf_url = best_loc.get("url_for_pdf") or best_loc.get("url")

            return {
                "is_oa": is_oa,
                "pdf_url": pdf_url,
                "oa_status": oa_status,
            }
        except requests.exceptions.HTTPError:
            return {"is_oa": False, "pdf_url": None, "oa_status": "error"}
