"""Проверка орфографии, пунктуации и оформления в диссертациях."""
from .models import Issue, CATEGORY_LABELS
from .engine import Checker

__all__ = ["Issue", "Checker", "CATEGORY_LABELS"]
__version__ = "1.0.0"
