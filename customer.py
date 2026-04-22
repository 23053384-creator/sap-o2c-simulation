"""
customer.py - Customer Master Data (Transaction XD01 / BP)
===========================================================
Course  : SAP DATA/Analytics Engineering (C_BCBDC) - KIIT
T-code  : XD01 (Create Customer), XD02 (Change), XD03 (Display)
Segment : General Data + Company Code Data + Sales Area Data

In SAP, the Customer Master is divided into three views:
  1. General Data      – name, address, communication
  2. Company Code Data – reconciliation account, payment terms, dunning
  3. Sales Area Data   – sales org, distribution channel, division,
                         pricing procedure, shipping conditions
"""

from utils import (
    generate_doc_number, today,
    print_header, print_step, print_field, print_success,
    PAYMENT_TERMS, INCOTERMS
)


class CustomerMaster:
    """
    Represents an SAP Customer Master record (KNA1 + KNB1 + KNVV tables).

    Attributes
    ----------
    customer_id  : str   – Unique customer number (account group KUNA)
    name         : str   – Customer name 1 (NAME1)
    city         : str   – City (ORT01)
    country      : str   – Country key (LAND1)
    currency     : str   – Customer currency (WAERS)
    sales_org    : str   – Sales organisation (VKORG)
    dist_channel : str   – Distribution channel (VTWEG)
    division     : str   – Division (SPART)
    payment_term : str   – Payment terms key (ZTERM)
    incoterm     : str   – Incoterms 1 (INCO1)
    recon_account: str   – Reconciliation GL account (AKONT)
    credit_limit : float – Customer credit limit (KLIMK)
    created_on   : str   – Creation date (ERDAT)
    """

    def __init__(
        self,
        name: str,
        street: str,
        city: str,
        postal_code: str,
        country: str,
        currency: str,
        sales_org: str,
        dist_channel: str,
        division: str,
        payment_term: str = "Z030",
        incoterm: str     = "CIF",
        credit_limit: float = 500_000.00,
        tax_number: str   = "27AABCU9603R1ZX",      # GSTIN (India example)
        recon_account: str = "140000",               # AR Reconciliation GL
    ):
        self.customer_id   = generate_doc_number("customer")
        self.name          = name
        self.street        = street
        self.city          = city
        self.postal_code   = postal_code
        self.country       = country
        self.currency      = currency
        self.sales_org     = sales_org
        self.dist_channel  = dist_channel
        self.division      = division
        self.payment_term  = payment_term
        self.incoterm      = incoterm
        self.credit_limit  = credit_limit
        self.tax_number    = tax_number
        self.recon_account = recon_account
        self.created_on    = today()
        self.open_orders   = 0.0    # running total of open order value
        self.open_items    = 0.0    # open FI items (unpaid invoices)

    # ── Display ──────────────────────────────────────────────────────────────

    def display(self) -> None:
        """Display the Customer Master record (mimics XD03)."""
        print_header(f"Customer Master Display  [T-code: XD03]")

        print("\n  ┌─ General Data (Table KNA1) ─────────────────────────────────┐")
        print_field("Customer Number (KUNNR)", self.customer_id)
        print_field("Name 1 (NAME1)",          self.name)
        print_field("Street (STRAS)",           self.street)
        print_field("City (ORT01)",             self.city)
        print_field("Postal Code (PSTLZ)",      self.postal_code)
        print_field("Country (LAND1)",          self.country)
        print_field("Tax Number (STCD1)",       self.tax_number)
        print_field("Created On (ERDAT)",       self.created_on)

        print("\n  ├─ Company Code Data (Table KNB1) ──────────────────────────┤")
        print_field("Reconcil. Account (AKONT)", self.recon_account)
        print_field("Payment Terms (ZTERM)",
                    f"{self.payment_term} – {PAYMENT_TERMS.get(self.payment_term, 'N/A')}")
        print_field("Currency (WAERS)",          self.currency)
        print_field("Credit Limit (KLIMK)",
                    f"{self.currency} {self.credit_limit:,.2f}")

        print("\n  └─ Sales Area Data (Table KNVV) ─────────────────────────────┘")
        print_field("Sales Organisation (VKORG)",   self.sales_org)
        print_field("Distribution Channel (VTWEG)", self.dist_channel)
        print_field("Division (SPART)",              self.division)
        print_field("Incoterms (INCO1)",
                    f"{self.incoterm} – {INCOTERMS.get(self.incoterm, 'N/A')}")

        print_success(f"Customer {self.customer_id} – {self.name} successfully displayed.")

    def __repr__(self) -> str:
        return (f"CustomerMaster(id={self.customer_id!r}, "
                f"name={self.name!r}, country={self.country!r})")


# ── Factory function ──────────────────────────────────────────────────────────

def create_customer(
    name: str,
    street: str,
    city: str,
    postal_code: str,
    country: str,
    currency: str,
    sales_org: str,
    dist_channel: str,
    division: str,
    **kwargs,
) -> CustomerMaster:
    """
    Simulate Transaction XD01 – Create Customer Master.

    Prints a process log identical to what an SAP consultant would see
    when creating a customer via the SAP GUI.
    """
    print_step(1, "Customer Master Creation  [T-code: XD01]")

    print("\n  Entering Customer Master – Account Group: KUNA (Sold-to Party)")
    print_field("Name",                name)
    print_field("Address",             f"{street}, {city} – {postal_code}")
    print_field("Country",             country)
    print_field("Sales Area",          f"{sales_org} / {dist_channel} / {division}")

    customer = CustomerMaster(
        name=name,
        street=street,
        city=city,
        postal_code=postal_code,
        country=country,
        currency=currency,
        sales_org=sales_org,
        dist_channel=dist_channel,
        division=division,
        **kwargs,
    )

    print_success(
        f"Customer {customer.customer_id} created successfully "
        f"[{customer.name}] on {customer.created_on}"
    )
    return customer
