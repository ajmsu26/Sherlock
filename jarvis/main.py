#!/usr/bin/env python3
"""
JARVIS v5 — AI Research Literature Review Agent
Dual Scopus search pipeline with 20-25 citations.

Usage:
    python main.py --topic "Your research topic" --format ieee
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime

from rich.console import Console
from rich.panel import Panel

from config import Config
from utils.claude_client import ClaudeClient
from agents.keyword_generator import KeywordGenerator
from agents.searcher import Searcher
from agents.deduplicator import Deduplicator
from agents.access_checker import AccessChecker
from agents.downloader import Downloader
from agents.writer import LiteratureReviewWriter
from agents.bibliography import BibliographyGenerator

console = Console()


def run_pipeline(topic: str, citation_format: str = "ieee") -> str:
    """Run the complete Jarvis pipeline."""
    start_time = time.time()

    console.print(Panel.fit(
        f"[bold cyan]JARVIS Research Agent v5[/bold cyan]\n"
        f"Topic: {topic}\n"
        f"Citation Format: {citation_format.upper()}\n"
        f"Search: Dual Scopus ({Config.SCOPUS_PRIMARY_COUNT} + {Config.SCOPUS_SECONDARY_COUNT})\n"
        f"Citation Target: {Config.MIN_CITATIONS}-{Config.MAX_CITATIONS} articles",
        border_style="cyan",
    ))

    try:
        Config.validate()
    except EnvironmentError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
        sys.exit(1)

    os.makedirs(Config.PDF_DIR, exist_ok=True)
    os.makedirs(Config.REVIEW_DIR, exist_ok=True)

    claude = ClaudeClient()

    # ─── STAGE 1: KEYWORD GENERATION ────────────────────────────
    console.print("\n[bold yellow]━━━ Stage 1: Generating Keywords ━━━[/bold yellow]")
    keyword_gen = KeywordGenerator(claude)
    search_params = keyword_gen.generate(topic)

    console.print(f"  Keywords: {', '.join(search_params['keywords'])}")
    console.print(f"  Primary query: {search_params['scopus_query_primary'][:100]}...")
    console.print(f"  Secondary query: {search_params['scopus_query_secondary'][:100]}...")

    # ─── STAGE 2: DUAL SCOPUS SEARCH ────────────────────────────
    console.print("\n[bold yellow]━━━ Stage 2: Searching Scopus (Dual Query) ━━━[/bold yellow]")
    searcher = Searcher()
    search_results = searcher.search_all(search_params)

    if search_results.get("errors"):
        for err in search_results["errors"]:
            console.print(f"  [red]Error:[/red] {err}")

    # ─── STAGE 3: DEDUPLICATION ─────────────────────────────────
    console.print("\n[bold yellow]━━━ Stage 3: Deduplicating Results ━━━[/bold yellow]")
    deduplicator = Deduplicator()
    unique_articles = deduplicator.deduplicate(search_results)

    # ─── STAGE 4: ACCESS CHECK ──────────────────────────────────
    console.print("\n[bold yellow]━━━ Stage 4: Checking Article Access ━━━[/bold yellow]")
    access_checker = AccessChecker()
    articles = access_checker.check_all(unique_articles)

    with_pdf = [a for a in articles if a.pdf_url]
    with_abstract = [a for a in articles if a.abstract and len(a.abstract) > 50]
    console.print(f"  With PDF links: {len(with_pdf)}")
    console.print(f"  With abstracts: {len(with_abstract)}")

    # ─── STAGE 5: DOWNLOAD & EXTRACT ────────────────────────────
    console.print("\n[bold yellow]━━━ Stage 5: Downloading Articles ━━━[/bold yellow]")
    downloader = Downloader()
    articles = downloader.download_all(articles)

    with_content = [a for a in articles if a.has_content()]
    with_full_text = [a for a in articles if a.full_text]
    abstract_only = [a for a in articles if not a.full_text and a.abstract and len(a.abstract) > 50]

    console.print(f"  Full text available: {len(with_full_text)}")
    console.print(f"  Abstract only: {len(abstract_only)}")
    console.print(f"  Total usable: {len(with_content)}")

    if not with_content:
        console.print("[red]No articles with readable content found. Cannot write review.[/red]")
        sys.exit(1)

    if len(with_content) < Config.MIN_CITATIONS:
        console.print(
            f"[yellow]Warning: Only {len(with_content)} usable articles, "
            f"target is {Config.MIN_CITATIONS}-{Config.MAX_CITATIONS}.[/yellow]"
        )

    # ─── STAGE 6: WRITE LITERATURE REVIEW ───────────────────────
    console.print("\n[bold yellow]━━━ Stage 6: Writing Literature Review ━━━[/bold yellow]")
    console.print(f"  Citation target: {Config.MIN_CITATIONS}-{Config.MAX_CITATIONS} articles")
    writer = LiteratureReviewWriter(claude, citation_format)
    review_data = writer.write_review(topic, with_content)

    console.print(f"  Sections written: {len(review_data['sections'])}")
    console.print(f"  Articles cited: {len(review_data['articles_used'])}")

    # ─── STAGE 7: GENERATE DOCX ────────────────────────────────
    console.print("\n[bold yellow]━━━ Stage 7: Generating Document ━━━[/bold yellow]")
    bib_gen = BibliographyGenerator(citation_format)
    docx_path = bib_gen.generate_docx(review_data, topic)

    # ─── SUMMARY ────────────────────────────────────────────────
    elapsed = time.time() - start_time
    minutes = int(elapsed // 60)
    seconds = int(elapsed % 60)

    console.print(Panel.fit(
        f"[bold green]Pipeline Complete![/bold green]\n\n"
        f"  Topic: {topic}\n"
        f"  Total unique articles: {len(unique_articles)}\n"
        f"  Full text downloaded: {len(with_full_text)}\n"
        f"  Abstract only: {len(abstract_only)}\n"
        f"  Articles cited: {len(review_data['articles_used'])}\n"
        f"  Sections written: {len(review_data['sections'])}\n"
        f"  Citation format: {citation_format.upper()}\n"
        f"  Time: {minutes}m {seconds}s\n\n"
        f"  Output: {docx_path}",
        border_style="green",
    ))

    # Save summary JSON
    summary = {
        "topic": topic,
        "citation_format": citation_format,
        "timestamp": datetime.now().isoformat(),
        "keywords": search_params["keywords"],
        "total_found": len(unique_articles),
        "full_text_count": len(with_full_text),
        "abstract_only_count": len(abstract_only),
        "cited": len(review_data["articles_used"]),
        "sections": [s["heading"] for s in review_data["sections"]],
        "elapsed_seconds": round(elapsed, 1),
        "articles": [a.to_dict() for a in review_data["articles_used"]],
    }
    summary_path = docx_path.replace(".docx", "_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    console.print(f"  Summary: {summary_path}")

    return docx_path


def main():
    parser = argparse.ArgumentParser(
        description="JARVIS v5 — AI Research Literature Review Agent",
    )
    parser.add_argument(
        "--topic", "-t", required=True,
        help="Research topic for the literature review",
    )
    parser.add_argument(
        "--format", "-f", choices=["ieee", "apa"],
        default=Config.DEFAULT_CITATION_FORMAT,
        help="Citation format (default: ieee)",
    )
    args = parser.parse_args()
    run_pipeline(args.topic, args.format)


if __name__ == "__main__":
    main()
