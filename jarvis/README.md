# JARVIS v5 — AI Research Literature Review Agent

Automated literature review agent. Runs dual Scopus searches (35 + 20 articles),
deduplicates, fetches abstracts, downloads open-access PDFs, selects the best 20-25
articles, writes a synthesized review with Claude Opus 4.6, applies 3-pass humanization
(24 AI-pattern rules), and outputs a formatted Word document with IEEE/APA citations.

## Quick Start

```bash
cd jarvis
pip install -r requirements.txt
cp .env.example .env          # Edit with your API keys
python main.py --topic "Your research topic" --format ieee
```

## Web UI

```bash
streamlit run web/app.py
```

## API Keys

| Key | Source | Cost |
|-----|--------|------|
| ANTHROPIC_API_KEY | console.anthropic.com | ~$2-4/review |
| ELSEVIER_API_KEY | dev.elsevier.com (MSU email) | Free |
| ELSEVIER_INST_TOKEN | MSU Library (optional) | Free |
| UNPAYWALL_EMAIL | Your MSU email | Free |

## Pipeline

```
Topic → 10 Keywords + 2 Scopus Queries
  → Scopus Search 1 (35 articles) + Scopus Search 2 (20 articles)
  → Deduplicate (~35-45 unique) → Fetch all abstracts
  → Check open access → Download PDFs
  → Select best 20-25 → Write review (Claude Opus 4.6)
  → 3-pass humanizer (24 rules) → .docx with references
```

## Deployment

**Local:** `python main.py` or `streamlit run web/app.py`
**Docker:** `docker-compose up` → http://localhost:8501
**Cloud:** Push to VPS with Docker, add Nginx + SSL
**Streamlit Cloud:** Push to GitHub → share.streamlit.io (add keys in Secrets)
