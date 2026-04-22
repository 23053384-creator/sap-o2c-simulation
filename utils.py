"""
utils.py - Shared Utilities for SAP SD Order-to-Cash Simulation
================================================================
Course  : SAP DATA/Analytics Engineering (C_BCBDC) - KIIT
Purpose : Document number generators, logging helpers, and
          shared constants used across all O2C modules.
"""

import random
import datetime

# ── Document Number Counters (in-memory, reset each run) ──────────────────────
_counters = {
    "sales_order":  10000000,   # VA01  → 10XXXXXX
    "delivery":     80000000,   # VL01N → 80XXXXXX
    "billing":      90000000,   # VF01  → 90XXXXXX
    "fi_document":  50000000,   # FI    → 50XXXXXX
    "customer":     1000,       # Customer master → 1XXX
    "material":     200,        # Material master → 2XX
}

def generate_doc_number(doc_type: str) -> str:
    """
    Generate a unique SAP-style document number for the given document type.

    Parameters
    ----------
    doc_type : str
        One of: 'sales_order', 'delivery', 'billing', 'fi_document',
                'customer', 'material'

    Returns
    -------
    str
        Zero-padded document number string (e.g. '10000001')
    """
    if doc_type not in _counters:
        raise ValueError(f"Unknown document type: '{doc_type}'")
    _counters[doc_type] += 1
    return str(_counters[doc_type])


def today() -> str:
    """Return today's date as DD.MM.YYYY (SAP standard date format)."""
    return datetime.date.today().strftime("%d.%m.%Y")


def future_date(days: int = 7) -> str:
    """Return a future date (today + `days`) in SAP DD.MM.YYYY format."""
    return (datetime.date.today() + datetime.timedelta(days=days)).strftime("%d.%m.%Y")


# ── Pretty-print helpers ──────────────────────────────────────────────────────

SEPARATOR = "=" * 70
THIN_LINE  = "-" * 70

def print_header(title: str) -> None:
    """Print a prominent section header."""
    print(f"\n{SEPARATOR}")
    print(f"  {title}")
    print(SEPARATOR)


def print_step(step_number: int, description: str) -> None:
    """Print a numbered process step."""
    print(f"\n{'─'*70}")
    print(f"  STEP {step_number}: {description}")
    print(f"{'─'*70}")


def print_field(label: str, value, indent: int = 4) -> None:
    """Print a single SAP field/value pair."""
    pad = " " * indent
    print(f"{pad}{label:<30}: {value}")


def print_success(message: str) -> None:
    """Print a ✓ success message."""
    print(f"\n  ✓  {message}")


def print_warning(message: str) -> None:
    """Print a ⚠ warning message."""
    print(f"\n  ⚠  {message}")


def print_error(message: str) -> None:
    """Print a ✗ error message."""
    print(f"\n  ✗  {message}")


# ── SAP Reference Data (Master Tables) ───────────────────────────────────────

PLANTS = {
    "1000": {"name": "Plant Hamburg",    "country": "DE", "storage_loc": "0001"},
    "2000": {"name": "Plant Mumbai",     "country": "IN", "storage_loc": "0002"},
    "3000": {"name": "Plant New Delhi",  "country": "IN", "storage_loc": "0003"},
}

SALES_ORGANIZATIONS = {
    "1000": {"name": "Sales Org Germany",      "currency": "EUR"},
    "2000": {"name": "Sales Org India",        "currency": "INR"},
}

DISTRIBUTION_CHANNELS = {
    "10": "Direct Sales",
    "20": "Retail",
    "30": "Online",
}

DIVISIONS = {
    "00": "Cross-Division",
    "10": "Electronics",
    "20": "Industrial",
}

PAYMENT_TERMS = {
    "Z001": "Immediate Payment",
    "Z030": "Net 30 Days",
    "Z060": "Net 60 Days",
}

INCOTERMS = {
    "CIF": "Cost, Insurance & Freight",
    "FOB": "Free On Board",
    "EXW": "Ex Works",
}

TAX_CODES = {
    "V0": "Input Tax 0%",
    "V1": "Input Tax 18% (GST)",
    "A1": "Output Tax 18% (GST)",
}
