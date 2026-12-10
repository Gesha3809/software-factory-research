"""Shared harness for the article experiments."""

from pathlib import Path

ARTICLE_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = ARTICLE_DIR / "project"
REPO_DIR = ARTICLE_DIR.parent
