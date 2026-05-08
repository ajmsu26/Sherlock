"""
JARVIS v5 — Streamlit Web Interface
Dual Scopus search, 20-25 citations, 3-pass humanizer.

Run: streamlit run web/app.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from config import Config
from utils.claude_client import ClaudeClient
from agents.keyword_generator import KeywordGenerator
from agents.searcher import Searcher
from agents.deduplicator import Deduplicator
from agents.access_checker import AccessChecker
from agents.downloader import Downloader
from agents.writer import LiteratureReviewWriter
from agents.bibliography import BibliographyGenerator


def main():
    st.set_page_config(page_title="JARVIS Research Agent", page_icon="🔬", layout="wide")
    st.title("🔬 JARVIS Research Agent v5")
    st.markdown("*Dual Scopus search — 20-25 cited articles — 3-pass humanizer*")

    with st.sidebar:
        st.header("API Keys")
        anthropic_key = st.text_input("Anthropic API Key", value=Config.ANTHROPIC_API_KEY, type="password")
        elsevier_key = st.text_input("Elsevier API Key", value=Config.ELSEVIER_API_KEY, type="password")
        elsevier_token = st.text_input("Elsevier Inst. Token (optional)", value=Config.ELSEVIER_INST_TOKEN, type="password")
        unpaywall_email = st.text_input("Unpaywall Email", value=Config.UNPAYWALL_EMAIL)
        citation_format = st.selectbox("Citation Format", ["IEEE", "APA"])

        st.divider()
        st.markdown("**Settings**")
        primary_count = st.slider("Primary search results", 20, 50, 35)
        secondary_count = st.slider("Secondary search results", 10, 30, 20)
        min_cite = st.slider("Min citations", 15, 25, 20)
        max_cite = st.slider("Max citations", 20, 30, 25)

    topic = st.text_area("Enter your research topic:", height=100,
        placeholder="e.g., Nuclear energy for data center cooling and power supply")

    if st.button("🚀 Start Review", type="primary") and topic:
        Config.ANTHROPIC_API_KEY = anthropic_key
        Config.ELSEVIER_API_KEY = elsevier_key
        Config.ELSEVIER_INST_TOKEN = elsevier_token
        Config.UNPAYWALL_EMAIL = unpaywall_email
        Config.SCOPUS_PRIMARY_COUNT = primary_count
        Config.SCOPUS_SECONDARY_COUNT = secondary_count
        Config.MIN_CITATIONS = min_cite
        Config.MAX_CITATIONS = max_cite

        missing = []
        if not Config.ANTHROPIC_API_KEY: missing.append("Anthropic API Key")
        if not Config.ELSEVIER_API_KEY: missing.append("Elsevier API Key")
        if not Config.UNPAYWALL_EMAIL: missing.append("Unpaywall Email")
        if missing:
            st.error(f"Missing: {', '.join(missing)}")
            return

        fmt = citation_format.lower()
        progress = st.progress(0)
        status = st.empty()

        try:
            status.info("Stage 1/7: Generating keywords...")
            progress.progress(5)
            claude = ClaudeClient()
            search_params = KeywordGenerator(claude).generate(topic)
            with st.expander("Keywords & Queries", expanded=True):
                st.write(search_params["keywords"])
                st.code(search_params["scopus_query_primary"])
                st.code(search_params["scopus_query_secondary"])

            status.info("Stage 2/7: Dual Scopus search...")
            progress.progress(15)
            search_results = Searcher().search_all(search_params)
            col1, col2 = st.columns(2)
            col1.metric("Primary search", len(search_results.get("scopus_primary", [])))
            col2.metric("Secondary search", len(search_results.get("scopus_secondary", [])))

            status.info("Stage 3/7: Deduplicating...")
            progress.progress(30)
            unique = Deduplicator().deduplicate(search_results)
            st.metric("Unique articles", len(unique))

            status.info("Stage 4/7: Checking access...")
            progress.progress(40)
            articles = AccessChecker().check_all(unique)

            status.info("Stage 5/7: Downloading & extracting...")
            progress.progress(50)
            articles = Downloader().download_all(articles)
            with_content = [a for a in articles if a.has_content()]
            col3, col4, col5 = st.columns(3)
            col3.metric("Full text", len([a for a in articles if a.full_text]))
            col4.metric("Abstract only", len([a for a in articles if not a.full_text and a.abstract]))
            col5.metric("Total usable", len(with_content))

            if not with_content:
                st.error("No usable articles found.")
                return

            status.info("Stage 6/7: Writing review (10-15 minutes)...")
            progress.progress(60)
            review_data = LiteratureReviewWriter(claude, fmt).write_review(topic, with_content)
            progress.progress(90)
            st.metric("Articles cited", len(review_data["articles_used"]))

            with st.expander("Preview", expanded=True):
                for s in review_data["sections"]:
                    st.subheader(s["heading"])
                    st.write(s["content"])

            status.info("Stage 7/7: Generating document...")
            progress.progress(95)
            docx_path = BibliographyGenerator(fmt).generate_docx(review_data, topic)
            progress.progress(100)

            status.success(f"Done! {len(review_data['articles_used'])} articles cited, "
                          f"{len(review_data['sections'])} sections.")

            with open(docx_path, "rb") as f:
                st.download_button("📄 Download .docx", f.read(),
                    file_name=os.path.basename(docx_path),
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    type="primary")

            with st.expander("References"):
                for a in review_data["articles_used"]:
                    st.write(a.format_ieee(a.ref_number or 0) if fmt == "ieee" else a.format_apa())

        except Exception as e:
            st.error(f"Error: {e}")
            raise


if __name__ == "__main__":
    main()
