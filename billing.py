"""
billing.py - Billing Document & FI Integration (VF01 / VF02 / VF03)
=====================================================================
Course  : SAP DATA/Analytics Engineering (C_BCBDC) - KIIT
T-codes : VF01 (Create Billing), VF02 (Change), VF03 (Display),
          FB70 (Manual Customer Invoice), F-28 (Incoming Payment)
Tables  : VBRK (Billing Header), VBRP (Billing Items),
          BKPF (FI Document Header), BSEG (FI Document Segments),
          BSID (Open Items – Customer), BSAD (Cleared Items)

O2C Steps 6 & 7:
  Step 6 – Billing Document (Invoice) creation from Delivery
  Step 7 – FI Accounting document created; Customer open item posted;
            Incoming payment simulation (account cleared)
"""

from utils import (
    generate_doc_number, today, future_date,
    print_header, print_step, print_field, print_success, print_warning,
    PAYMENT_TERMS
)


# ── FI Accounting Document Line ───────────────────────────────────────────────

class FILineItem:
    """
    Represents one line in an FI accounting document (Table BSEG).

    Fields mirror BSEG key columns:
    BUKRS  – Company code
    BELNR  – Accounting document number
    GJAHR  – Fiscal year
    BUZEI  – Line item number
    KOART  – Account type (D=Customer, S=GL)
    HKONT  – GL Account
    KUNNR  – Customer (for account type D)
    DMBTR  – Amount in local currency
    SHKZG  – Debit/Credit indicator (S=Debit, H=Credit)
    SGTXT  – Item text
    """

    def __init__(
        self,
        line_no: int,
        account_type: str,   # 'D' = Customer, 'S' = GL
        account: str,
        amount: float,
        dc_indicator: str,   # 'S' = Debit, 'H' = Credit
        text: str,
        cost_center: str = None,
    ):
        self.line_no       = line_no
        self.account_type  = account_type
        self.account       = account
        self.amount        = amount
        self.dc_indicator  = dc_indicator
        self.text          = text
        self.cost_center   = cost_center

    @property
    def debit_credit(self):
        return "Debit" if self.dc_indicator == "S" else "Credit"

    def __repr__(self):
        return (f"FILine({self.line_no}: {self.debit_credit} "
                f"{self.account} {self.amount:,.2f})")


# ── FI Accounting Document ────────────────────────────────────────────────────

class AccountingDocument:
    """
    FI Accounting Document (Tables BKPF + BSEG).

    BKPF header fields
    -------------------
    BELNR  : Document number
    BLART  : Document type (RV=Billing, DZ=Customer Payment)
    BLDAT  : Document date
    BUDAT  : Posting date
    WAERS  : Currency
    XBLNR  : Reference (billing/SO number)
    BKTXT  : Document header text
    """

    def __init__(
        self,
        doc_type: str,
        currency: str,
        reference: str,
        doc_text: str,
        company_code: str = "1000",
        fiscal_year: str  = "2025",
    ):
        self.doc_number    = generate_doc_number("fi_document")
        self.doc_type      = doc_type
        self.company_code  = company_code
        self.fiscal_year   = fiscal_year
        self.currency      = currency
        self.reference     = reference
        self.doc_text      = doc_text
        self.doc_date      = today()
        self.posting_date  = today()
        self.line_items: list[FILineItem] = []
        self.cleared       = False
        self.clearing_doc  = None

    def add_line(self, account_type, account, amount, dc, text, cost_center=None):
        line = FILineItem(
            line_no      = len(self.line_items) + 1,
            account_type = account_type,
            account      = account,
            amount       = amount,
            dc_indicator = dc,
            text         = text,
            cost_center  = cost_center,
        )
        self.line_items.append(line)
        return line

    @property
    def total_debits(self):
        return sum(l.amount for l in self.line_items if l.dc_indicator == "S")

    @property
    def total_credits(self):
        return sum(l.amount for l in self.line_items if l.dc_indicator == "H")

    @property
    def is_balanced(self):
        return abs(self.total_debits - self.total_credits) < 0.01

    def display(self) -> None:
        print(f"\n  ── FI Document {self.doc_number} (Type: {self.doc_type}) ────────────────")
        print_field("  Company Code",    self.company_code)
        print_field("  Document Date",   self.doc_date)
        print_field("  Posting Date",    self.posting_date)
        print_field("  Fiscal Year",     self.fiscal_year)
        print_field("  Currency",        self.currency)
        print_field("  Reference",       self.reference)
        print_field("  Header Text",     self.doc_text)
        print_field("  Balanced",        "✓ Yes" if self.is_balanced else "✗ No")

        print(f"\n  {'Ln':<4} {'Acct Type':<10} {'Account':<12} "
              f"{'D/C':<8} {'Amount':>14}  Text")
        print(f"  {'─'*66}")
        for l in self.line_items:
            ctr = f" | CC: {l.cost_center}" if l.cost_center else ""
            print(f"  {l.line_no:<4} {l.account_type:<10} {l.account:<12} "
                  f"{l.debit_credit:<8} {l.amount:>14,.2f}  {l.text}{ctr}")
        print(f"  {'─'*66}")
        print(f"  {'':24} {'Debits:':>20} {self.total_debits:>14,.2f}")
        print(f"  {'':24} {'Credits:':>20} {self.total_credits:>14,.2f}")


# ── Billing Item ──────────────────────────────────────────────────────────────

class BillingItem:
    """Represents a billing document line item (Table VBRP)."""

    def __init__(self, delivery_item, billing_qty: int = None):
        self.item_number   = delivery_item.item_number
        self.material      = delivery_item.material
        self.billing_qty   = billing_qty or delivery_item.delivery_qty
        self.uom           = delivery_item.material.base_uom
        self.unit_price    = delivery_item.material.list_price
        self.discount_pct  = 0.05
        self.net_value     = (self.unit_price * self.billing_qty
                              * (1 - self.discount_pct))
        self.tax_amount    = self.net_value * delivery_item.material.tax_rate
        self.gross_value   = self.net_value + self.tax_amount
        self.delivery_item = delivery_item


# ── Billing Document ──────────────────────────────────────────────────────────

class BillingDocument:
    """
    Billing Document / Invoice (Tables VBRK + VBRP).

    Key VBRK header fields
    ----------------------
    VBELN   : Billing document number (90XXXXXX)
    FKART   : Billing type (F2 = Invoice)
    KUNRG   : Payer (partner function RG)
    FKDAT   : Billing date
    WAERK   : Document currency
    NETWR   : Net value
    MWSBK   : Tax amount
    RFBSK   : Transfer status to FI (A = Posted to FI)
    """

    def __init__(self, delivery, billing_type: str = "F2"):
        self.billing_number  = generate_doc_number("billing")
        self.billing_type    = billing_type    # F2 = Invoice
        self.delivery        = delivery
        self.sales_order     = delivery.sales_order
        self.customer        = delivery.sales_order.customer
        self.billing_date    = today()
        self.due_date        = future_date(30)   # based on NET 30
        self.currency        = self.customer.currency
        self.payment_term    = self.customer.payment_term
        self.fi_transfer     = "Not Posted"    # RFBSK
        self.accounting_doc  = None            # Created on VF01 save

        # Build billing items from delivery
        self.items: list[BillingItem] = []
        for d_item in delivery.items:
            self.items.append(BillingItem(d_item))

    @property
    def total_net_value(self):
        return sum(i.net_value for i in self.items)

    @property
    def total_tax(self):
        return sum(i.tax_amount for i in self.items)

    @property
    def total_gross_value(self):
        return self.total_net_value + self.total_tax

    def _create_accounting_document(self) -> AccountingDocument:
        """
        Create the FI accounting document on billing save.
        Document Type RV (Billing Document Transfer).

        Entries:
          Debit  → Customer Receivables (140000)
          Credit → Revenue Account    (800000)
          Credit → Tax Payable        (175000)
        """
        acct_doc = AccountingDocument(
            doc_type  = "RV",
            currency  = self.currency,
            reference = self.billing_number,
            doc_text  = f"Invoice {self.billing_number} / SO {self.sales_order.order_number}",
        )

        # Line 1: Debit Customer (AR – Accounts Receivable)
        acct_doc.add_line(
            account_type = "D",
            account      = self.customer.customer_id,
            amount       = self.total_gross_value,
            dc           = "S",   # Debit
            text         = f"Invoice {self.billing_number} – {self.customer.name}",
        )

        # Line 2: Credit Revenue per item
        for item in self.items:
            acct_doc.add_line(
                account_type = "S",
                account      = "800000",   # Revenue GL
                amount       = item.net_value,
                dc           = "H",        # Credit
                text         = f"Revenue – {item.material.description}",
                cost_center  = "CC-SALES",
            )

        # Line 3: Credit Tax Payable (GST Output)
        acct_doc.add_line(
            account_type = "S",
            account      = "175000",   # Output Tax GL
            amount       = self.total_tax,
            dc           = "H",        # Credit
            text         = "Output GST 18% (A1)",
        )

        self.fi_transfer = "Posted"
        return acct_doc

    def display(self) -> None:
        """Display the Billing Document (mimics VF03)."""
        print_header(f"Billing Document Display  [T-code: VF03]")

        print("\n  ── Header Data (Table VBRK) ──────────────────────────────────")
        print_field("Billing Doc Number (VBELN)",   self.billing_number)
        print_field("Billing Type (FKART)",
                    f"{self.billing_type} – Customer Invoice")
        print_field("Payer (KUNRG)",
                    f"{self.customer.customer_id} – {self.customer.name}")
        print_field("Billing Date (FKDAT)",          self.billing_date)
        print_field("Due Date",                      self.due_date)
        print_field("Payment Terms (ZTERM)",
                    f"{self.payment_term} – "
                    f"{PAYMENT_TERMS.get(self.payment_term, 'N/A')}")
        print_field("Currency (WAERK)",              self.currency)
        print_field("Net Value (NETWR)",
                    f"{self.currency} {self.total_net_value:,.2f}")
        print_field("Tax Amount (MWSBK)",
                    f"{self.currency} {self.total_tax:,.2f}")
        print_field("Gross Value",
                    f"{self.currency} {self.total_gross_value:,.2f}")
        print_field("FI Transfer Status (RFBSK)",    self.fi_transfer)
        if self.accounting_doc:
            print_field("Accounting Document",       self.accounting_doc.doc_number)

        for item in self.items:
            print(f"\n  ── Billing Item {item.item_number:04d} (Table VBRP) ────────────────────")
            print_field("  Material (MATNR)",       item.material.material_number)
            print_field("  Description",             item.material.description)
            print_field("  Billing Qty",
                        f"{item.billing_qty} {item.uom}")
            print_field("  Unit Price (PR00)",
                        f"{self.currency} {item.unit_price:,.2f}")
            print_field("  Discount (K007, 5%)",
                        f"-{self.currency} {item.net_value * 0.0526:,.2f}")
            print_field("  Net Value (NETWR)",
                        f"{self.currency} {item.net_value:,.2f}")
            print_field("  Tax (MWST 18%)",
                        f"{self.currency} {item.tax_amount:,.2f}")
            print_field("  Gross Value",
                        f"{self.currency} {item.gross_value:,.2f}")

        if self.accounting_doc:
            self.accounting_doc.display()

        print_success(
            f"Billing Document {self.billing_number} – "
            f"FI Transfer: {self.fi_transfer}"
        )

    def __repr__(self):
        return (f"BillingDocument(num={self.billing_number!r}, "
                f"value={self.total_gross_value:,.2f})")


# ── Payment ───────────────────────────────────────────────────────────────────

class IncomingPayment:
    """
    Simulates an incoming customer payment (T-code F-28 / FB05).
    Clears the open item in BSID → moves it to BSAD (cleared items).

    Document type DZ – Customer Payment
    Movement: Debit Bank Account, Credit Customer AR
    """

    def __init__(self, billing_doc: BillingDocument, payment_amount: float = None):
        self.payment_doc_number = generate_doc_number("fi_document")
        self.billing_doc        = billing_doc
        self.customer           = billing_doc.customer
        self.payment_amount     = payment_amount or billing_doc.total_gross_value
        self.payment_date       = today()
        self.bank_account       = "113100"    # House Bank GL
        self.payment_method     = "T"         # Bank Transfer (ZLSCH)
        self.reference          = f"PAY-{billing_doc.billing_number}"
        self.cleared            = False

    def post(self) -> AccountingDocument:
        """Post the incoming payment and clear the open item."""
        pay_doc = AccountingDocument(
            doc_type  = "DZ",
            currency  = self.billing_doc.currency,
            reference = self.reference,
            doc_text  = (f"Payment from {self.customer.name} "
                         f"for Invoice {self.billing_doc.billing_number}"),
        )

        # Debit Bank
        pay_doc.add_line(
            account_type = "S",
            account      = self.bank_account,
            amount       = self.payment_amount,
            dc           = "S",    # Debit
            text         = f"Bank receipt – {self.reference}",
        )

        # Credit Customer (clears open item)
        pay_doc.add_line(
            account_type = "D",
            account      = self.customer.customer_id,
            amount       = self.payment_amount,
            dc           = "H",    # Credit
            text         = f"Clearing invoice {self.billing_doc.billing_number}",
        )

        self.cleared = True
        self.billing_doc.accounting_doc.cleared      = True
        self.billing_doc.accounting_doc.clearing_doc = pay_doc.doc_number

        return pay_doc


# ── Factory functions ─────────────────────────────────────────────────────────

def create_billing(delivery) -> BillingDocument:
    """
    Simulate T-code VF01 – Create Billing Document.
    """
    print_step(6, "Billing Document Creation  [T-code: VF01]")
    print(f"\n  Creating F2 Invoice from Delivery {delivery.delivery_number}…")
    print_field("  Billing Type",   "F2 – Customer Invoice")
    print_field("  Payer",
                f"{delivery.sales_order.customer.customer_id} – "
                f"{delivery.sales_order.customer.name}")

    billing = BillingDocument(delivery)

    print(f"\n  Running pricing redetermination…")
    print(f"  Transferring to Financial Accounting (FI)…")
    billing.accounting_doc = billing._create_accounting_document()

    billing.display()
    print_success(
        f"Billing Document {billing.billing_number} created. "
        f"FI Document {billing.accounting_doc.doc_number} posted. "
        f"AR open item created."
    )
    return billing


def post_incoming_payment(billing_doc: BillingDocument) -> AccountingDocument:
    """
    Simulate T-code F-28 – Post Incoming Payment and clear customer open item.
    """
    print_step(7, "Incoming Payment & Account Clearing  [T-code: F-28]")
    print(f"\n  Posting customer payment for Invoice {billing_doc.billing_number}…")
    print_field("  Customer",
                f"{billing_doc.customer.customer_id} – {billing_doc.customer.name}")
    print_field("  Invoice Amount",
                f"{billing_doc.currency} {billing_doc.total_gross_value:,.2f}")
    print_field("  Payment Method",   "T – Bank Transfer")

    payment = IncomingPayment(billing_doc)
    pay_doc = payment.post()

    print(f"\n  ── Payment Accounting Entry (FI Document Type DZ) ────────────")
    pay_doc.display()

    print(f"\n  ── Open Item Clearing Status ─────────────────────────────────")
    print_field("  Cleared Open Item",    billing_doc.accounting_doc.doc_number)
    print_field("  Clearing Document",    billing_doc.accounting_doc.clearing_doc)
    print_field("  Open Item Table",      "BSID → moved to BSAD (cleared)")
    print_field("  Customer Balance",     f"{billing_doc.currency} 0.00 (Fully cleared)")

    print_success(
        f"Payment {pay_doc.doc_number} posted. "
        f"Invoice {billing_doc.billing_number} fully cleared. "
        f"O2C Cycle COMPLETE."
    )
    return pay_doc
