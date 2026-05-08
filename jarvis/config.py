import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Anthropic
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    CLAUDE_MODEL = "claude-opus-4-6"

    # Elsevier (Scopus + ScienceDirect)
    ELSEVIER_API_KEY = os.getenv("ELSEVIER_API_KEY", "")
    ELSEVIER_INST_TOKEN = os.getenv("ELSEVIER_INST_TOKEN", "")
    SCOPUS_SEARCH_URL = "https://api.elsevier.com/content/search/scopus"
    SCIDIR_SEARCH_URL = "https://api.elsevier.com/content/search/sciencedirect"
    ELSEVIER_ARTICLE_URL = "https://api.elsevier.com/content/article/doi/"

    # Unpaywall
    UNPAYWALL_EMAIL = os.getenv("UNPAYWALL_EMAIL", "")
    UNPAYWALL_URL = "https://api.unpaywall.org/v2/"

    # Defaults
    DEFAULT_CITATION_FORMAT = os.getenv("DEFAULT_CITATION_FORMAT", "ieee")

    # Search counts
    SCOPUS_PRIMARY_COUNT = 35      # Main Boolean query
    SCOPUS_SECONDARY_COUNT = 20    # Alternate keyword search
    KEYWORD_COUNT = 10
    FUZZY_MATCH_THRESHOLD = 85

    # Citation requirements
    MIN_CITATIONS = 20
    MAX_CITATIONS = 25

    # Paths
    OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")
    PDF_DIR = os.path.join(OUTPUT_DIR, "pdfs")
    REVIEW_DIR = os.path.join(OUTPUT_DIR, "reviews")

    @classmethod
    def validate(cls):
        missing = []
        if not cls.ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        if not cls.ELSEVIER_API_KEY:
            missing.append("ELSEVIER_API_KEY")
        if not cls.UNPAYWALL_EMAIL:
            missing.append("UNPAYWALL_EMAIL")
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                f"Copy .env.example to .env and fill in your values."
            )
