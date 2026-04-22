"""
main.py - SAP SD Order-to-Cash (O2C) Simulation – Entry Point
==============================================================
Course  : SAP DATA/Analytics Engineering (C_BCBDC) – KIIT
Author  : [Your Name / Roll Number]
Date    : 2025

Description
-----------
End-to-end simulation of the SAP SD Order-to-Cash business process
using Python. Covers all 7 major O2C steps without requiring a
live SAP system.

O2C Process Flow
----------------
  STEP 1  │ Customer Master Creation        (XD01)
  STEP 2  │ Sales Order Creation            (VA01)
  STEP 3  │ Availability Check & Scheduling (ATP)
  STEP 4  │ Outbound Delivery Creation      (VL01N)
  STEP 5  │ Post Goods Issue (PGI)          (VL09)
  STEP 6  │ Billing Document Creation       (VF01)
  STEP 7  │ Incoming Payment Posting        (F-28)

How to Run
----------
  python main.py

Dependencies
------------
  Pure Python 3.8+ – no external packages required.

SAP Tables Simulated
--------------------
  KNA1, KNB1, KNVV  – Customer Master
  VBAK, VBAP, VBEP  – Sales Order
  LIKP, LIPS         – Delivery
  MKPF, MSEG         – Material Document (PGI)
  VBRK, VBRP         – Billing
  BKPF, BSEG, BSID   – FI Accounting
"""

# ── Standard library ──────────────────────────────────────────────────────────
import sys

# ── Project modules ──────────────────────────────────────────────────────────
from utils import (
    print_header, print_step, print_field,
    print_success, print_warning, SEPARATOR, THIN_LINE, today
)
from customer import create_customer
from sales_order import create_sales_order, Material
from delivery import create_delivery, post_goods_issue
from billing import create_billing, post_incoming_payment


# ─────────────────────────────────────────────────────────────────────────────
# MASTER DATA SETUP
# ─────────────────────────────────────────────────────────────────────────────

def setup_material_master() -> list[Material]:
    """
    Define sample Material Master records.
    In SAP these live in MARA (General), MARC (Plant), MVKE (Sales).
    T-code: MM01 (Create Material)
    """
    materials = [
        Material(
            material_number = "MAT-1001",
            description     = "Industrial Servo Motor 5kW",
            base_uom        = "EA",          # Each
            material_group  = "MOTOR-IND",
            gross_weight    = 42.5,          # kg
            net_weight      = 38.0,
            list_price      = 85_000.00,     # INR per unit
            tax_rate        = 0.18,          # GST 18%
            available_stock = 200,
        ),
        Material(
            material_number = "MAT-1002",
            description     = "PLC Control Unit – Siemens S7",
            base_uom        = "EA",
            material_group  = "CTRL-SYS",
            gross_weight    = 8.2,
            net_weight      = 7.0,
            list_price      = 45_000.00,
            tax_rate        = 0.18,
            available_stock = 350,
        ),
        Material(
            material_number = "MAT-1003",
            description     = "Heavy Duty Cable Harness – 50m",
            base_uom        = "ROL",         # Roll
            material_group  = "CABLE",
            gross_weight    = 18.5,
            net_weight      = 16.0,
            list_price      = 12_500.00,
            tax_rate        = 0.18,
            available_stock = 100,
        ),
    ]
    return materials


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY REPORT
# ─────────────────────────────────────────────────────────────────────────────

def print_summary_report(customer, sales_order, delivery, billing_doc, pay_doc):
    """
    Print the final O2C Document Flow summary.
    Mirrors the SAP Document Flow view accessible via VA03 → Environment → Doc Flow.
    """
    print(f"\n\n{SEPARATOR}")
    print(f"  ORDER-TO-CASH DOCUMENT FLOW – SUMMARY REPORT")
    print(f"  Generated: {today()}")
    print(SEPARATOR)

    print(f"""
  ┌──────────────────────────────────────────────────────────────────┐
  │               SAP SD DOCUMENT FLOW (T-code: VA03)               │
  ├────┬───────────────────────┬─────────────────┬──────────────────┤
  │ #  │ Document Type         │ Document Number │ Status           │
  ├────┼───────────────────────┼─────────────────┼──────────────────┤
  │ 1  │ Customer Master       │ {customer.customer_id:<15} │ Active           │
  │ 2  │ Sales Order (VA01)    │ {sales_order.order_number:<15} │ {sales_order.status:<16} │
  │ 3  │ ATP Check             │ Confirmed        │ ✓ ATP OK         │
  │ 4  │ Outbound Delivery     │ {delivery.delivery_number:<15} │ {delivery.overall_status:<16} │
  │ 5  │ PGI Material Doc.     │ {delivery.material_doc_number:<15} │ Posted           │
  │ 6  │ Billing Document      │ {billing_doc.billing_number:<15} │ Posted to FI     │
  │ 7  │ FI Invoice (RV)       │ {billing_doc.accounting_doc.doc_number:<15} │ Posted           │
  │ 8  │ FI Payment (DZ)       │ {pay_doc.doc_number:<15} │ Cleared          │
  └────┴───────────────────────┴─────────────────┴──────────────────┘
""")

    print(f"  ── Financial Summary ─────────────────────────────────────────────")
    print_field("  Customer",         f"{customer.customer_id} – {customer.name}")
    print_field("  Sales Order",      sales_order.order_number)
    print_field("  Order Items",      len(sales_order.items))
    print_field("  Net Revenue",
                f"{billing_doc.currency} {billing_doc.total_net_value:>12,.2f}")
    print_field("  GST / Tax",
                f"{billing_doc.currency} {billing_doc.total_tax:>12,.2f}")
    print_field("  Total Invoice",
                f"{billing_doc.currency} {billing_doc.total_gross_value:>12,.2f}")
    print_field("  Payment Received",
                f"{billing_doc.currency} {billing_doc.total_gross_value:>12,.2f}")
    print_field("  Open A/R Balance",
                f"{billing_doc.currency}           0.00  ← Fully Cleared")

    print(f"\n  ── GL Account Impact Summary ──────────────────────────────────")
    print(f"  {'GL Account':<40} {'Dr':>14}  {'Cr':>14}")
    print(f"  {'─'*72}")
    print(f"  {'140000 – Accounts Receivable':<40} "
          f"{billing_doc.total_gross_value:>14,.2f}  {'':>14}")
    print(f"  {'800000 – Revenue':<40} "
          f"{'':>14}  {billing_doc.total_net_value:>14,.2f}")
    print(f"  {'175000 – Output GST Payable':<40} "
          f"{'':>14}  {billing_doc.total_tax:>14,.2f}")
    print(f"  {'113100 – Bank Account':<40} "
          f"{billing_doc.total_gross_value:>14,.2f}  {'':>14}")
    print(f"  {'500000 – Cost of Goods Sold':<40} "
          f"{'<at cost>':>14}  {'':>14}")
    print(f"  {'310000 – Finished Goods Inventory':<40} "
          f"{'':>14}  {'<at cost>':>14}")
    print(f"  {'─'*72}")

    print(f"\n  ── SAP T-Code Summary ─────────────────────────────────────────")
    tcodes = [
        ("XD01", "Create Customer Master"),
        ("VA01", "Create Sales Order"),
        ("V_V2", "ATP – Availability Check"),
        ("VL01N","Create Outbound Delivery"),
        ("LT0A", "Create Transfer Order (Picking)"),
        ("VL09", "Post Goods Issue (PGI)"),
        ("VF01", "Create Billing Document"),
        ("F-28", "Post Incoming Payment"),
        ("FB03", "Display FI Documents"),
        ("VA03", "Display Document Flow"),
    ]
    for tcode, desc in tcodes:
        print(f"  [{tcode:<6}]  {desc}")

    print(f"\n{SEPARATOR}")
    print(f"  ✓  Order-to-Cash Cycle COMPLETED SUCCESSFULLY")
    print(f"     All 7 O2C steps executed. AR fully cleared. Revenue recognised.")
    print(SEPARATOR)
    print()


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ORCHESTRATOR
# ─────────────────────────────────────────────────────────────────────────────

def run_o2c_cycle():
    """
    Orchestrates the complete Order-to-Cash process simulation.
    Each function call maps directly to a real SAP transaction.
    """
    print_header("SAP SD – ORDER-TO-CASH (O2C) SIMULATION")
    print(f"  Course  : SAP DATA / Analytics Engineering (C_BCBDC) – KIIT")
    print(f"  Date    : {today()}")
    print(f"  Purpose : End-to-end O2C cycle demonstration (no live SAP needed)")

    # ── Material Master ──────────────────────────────────────────────────────
    print_header("Master Data Setup  [T-code: MM03 – Material Master Display]")
    materials = setup_material_master()
    print(f"\n  {len(materials)} materials loaded into simulation master data:")
    for m in materials:
        print_field(f"  {m.material_number}", m.description)
        print_field(f"    List Price",
                    f"INR {m.list_price:,.2f} / {m.base_uom} | "
                    f"Stock: {m.available_stock} {m.base_uom}")

    # ── STEP 1: Customer Master ──────────────────────────────────────────────
    customer = create_customer(
        name          = "Tata Automation & Drives Ltd.",
        street        = "Plot 42, MIDC Industrial Area, Andheri East",
        city          = "Mumbai",
        postal_code   = "400093",
        country       = "IN",
        currency      = "INR",
        sales_org     = "2000",
        dist_channel  = "10",
        division      = "20",
        payment_term  = "Z030",
        incoterm      = "CIF",
        credit_limit  = 5_000_000.00,
        tax_number    = "27AADCT1234F1ZX",
    )
    customer.display()

    # ── STEP 2 & 3: Sales Order + ATP ───────────────────────────────────────
    order_items = [
        {"material": materials[0], "qty": 10, "plant": "2000"},   # 10× Servo Motors
        {"material": materials[1], "qty": 5,  "plant": "2000"},   # 5× PLC Units
        {"material": materials[2], "qty": 20, "plant": "2000"},   # 20× Cable Harnesses
    ]

    sales_order = create_sales_order(
        customer     = customer,
        materials_data = order_items,
        sales_org    = "2000",
        dist_channel = "10",
        division     = "20",
    )

    # Mark sales order as "In Process" after successful creation
    sales_order.status = "In Process"

    # ── STEP 4: Outbound Delivery ────────────────────────────────────────────
    delivery = create_delivery(sales_order)

    # ── STEP 5: Post Goods Issue ─────────────────────────────────────────────
    mat_doc_number = post_goods_issue(delivery)

    # ── STEP 6: Billing Document ─────────────────────────────────────────────
    billing_doc = create_billing(delivery)

    # Mark order as complete
    sales_order.status = "Completed"

    # ── STEP 7: Incoming Payment ─────────────────────────────────────────────
    pay_doc = post_incoming_payment(billing_doc)

    # ── FINAL: Document Flow Summary ────────────────────────────────────────
    print_summary_report(customer, sales_order, delivery, billing_doc, pay_doc)


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        run_o2c_cycle()
    except KeyboardInterrupt:
        print("\n\n  Simulation interrupted by user.")
        sys.exit(0)
    except Exception as exc:
        print(f"\n  ERROR: {exc}")
        raise
