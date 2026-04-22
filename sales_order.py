"""
sales_order.py - Sales Order Processing (Transaction VA01)
===========================================================
Course  : SAP DATA/Analytics Engineering (C_BCBDC) - KIIT
T-codes : VA01 (Create), VA02 (Change), VA03 (Display)
Tables  : VBAK (Header), VBAP (Items), VBKD (Business Data),
          VBEP (Schedule Lines), VBPA (Partners)

O2C Step 2 & 3:
  • Sales Order creation with header and item data
  • Automatic Pricing (condition technique: RVAA01)
  • Availability Check (ATP – Available-to-Promise)
  • Delivery Scheduling (backward + forward scheduling)
"""

import random
from utils import (
    generate_doc_number, today, future_date,
    print_header, print_step, print_field, print_success, print_warning,
    PLANTS, PAYMENT_TERMS
)


# ── Material Master (simplified) ──────────────────────────────────────────────

class Material:
    """
    Simplified Material Master record (Tables MARA, MARC, MVKE).
    In a real SAP system this spans 40+ views.
    """
    def __init__(
        self,
        material_number: str,
        description: str,
        base_uom: str,        # Base Unit of Measure (MEINS)
        material_group: str,  # MATKL
        gross_weight: float,  # BRGEW (kg)
        net_weight: float,    # NTGEW (kg)
        list_price: float,    # Condition type PR00
        tax_rate: float = 0.18,  # GST 18%
        available_stock: int = 500,
    ):
        self.material_number  = material_number
        self.description      = description
        self.base_uom         = base_uom
        self.material_group   = material_group
        self.gross_weight     = gross_weight
        self.net_weight       = net_weight
        self.list_price       = list_price
        self.tax_rate         = tax_rate
        self.available_stock  = available_stock   # ATP stock

    def __repr__(self):
        return f"Material({self.material_number!r}, {self.description!r})"


# ── Pricing (Condition Technique) ─────────────────────────────────────────────

class PricingResult:
    """
    Mirrors SAP's condition technique output (Transaction VK13 / procedure RVAA01).
    Condition types: PR00, K007 (discount), MWST (tax), NETWR (net value)
    """
    def __init__(
        self,
        material: Material,
        quantity: int,
        discount_pct: float = 0.05,   # 5% customer-specific discount (K007)
    ):
        self.quantity      = quantity
        self.list_price    = material.list_price           # PR00
        self.gross_value   = self.list_price * quantity    # KZWI1
        self.discount_amt  = self.gross_value * discount_pct  # K007
        self.net_value     = self.gross_value - self.discount_amt  # NETWR
        self.tax_amount    = self.net_value * material.tax_rate    # MWST
        self.total_value   = self.net_value + self.tax_amount      # KWMENG

    def display(self, indent=4):
        pad = " " * indent
        print(f"{pad}{'Condition':<28} {'Amount':>14}")
        print(f"{pad}{'-'*44}")
        print(f"{pad}{'PR00  List Price':<28} {self.list_price:>14,.2f} /unit")
        print(f"{pad}{'      × Quantity':<28} {self.quantity:>14}")
        print(f"{pad}{'      Gross Value':<28} {self.gross_value:>14,.2f}")
        print(f"{pad}{'K007  Discount (5%)':<28} {-self.discount_amt:>14,.2f}")
        print(f"{pad}{'      Net Value (NETWR)':<28} {self.net_value:>14,.2f}")
        print(f"{pad}{'MWST  GST / Tax (18%)':<28} {self.tax_amount:>14,.2f}")
        print(f"{pad}{'-'*44}")
        print(f"{pad}{'      TOTAL Order Value':<28} {self.total_value:>14,.2f}")


# ── Sales Order Item ──────────────────────────────────────────────────────────

class SalesOrderItem:
    """
    Represents a single line item in a Sales Order (Table VBAP).

    Key fields
    ----------
    item_number    : POSNR  (10, 20, 30 …)
    material       : MATNR
    quantity       : KWMENG
    uom            : VRKME  (sales unit)
    plant          : WERKS
    storage_loc    : LGORT
    confirmed_qty  : Quantity confirmed by ATP check
    delivery_date  : Scheduled delivery date (from VBEP)
    pricing        : PricingResult object
    """
    def __init__(
        self,
        item_number: int,
        material: Material,
        quantity: int,
        plant: str,
        discount_pct: float = 0.05,
    ):
        self.item_number   = item_number
        self.material      = material
        self.quantity      = quantity
        self.plant         = plant
        self.storage_loc   = PLANTS[plant]["storage_loc"]
        self.pricing       = PricingResult(material, quantity, discount_pct)

        # ATP – Availability Check
        self.confirmed_qty, self.atp_message = self._run_atp_check()
        # Delivery Scheduling
        self.requested_del_date  = future_date(7)
        self.confirmed_del_date  = future_date(5) if self.confirmed_qty > 0 else future_date(14)
        self.material_avail_date = future_date(3)
        self.loading_date        = future_date(4)
        self.goods_issue_date    = future_date(4)

    def _run_atp_check(self):
        """
        Simulate SAP ATP (Available-to-Promise) check.
        Checking rule 'A' – Individual requirements with replenishment lead time.
        """
        stock = self.material.available_stock
        if stock >= self.quantity:
            self.material.available_stock -= self.quantity
            return self.quantity, "ATP confirmed – sufficient stock available"
        elif stock > 0:
            self.material.available_stock = 0
            return stock, f"Partial confirmation – only {stock} units available"
        else:
            return 0, "ATP failed – no stock available (back-order created)"


# ── Sales Order Header ────────────────────────────────────────────────────────

class SalesOrder:
    """
    Sales Order header + items (Tables VBAK + VBAP).

    Key header fields
    -----------------
    order_number  : VBELN
    order_type    : AUART  (OR = Standard Order)
    sales_org     : VKORG
    dist_channel  : VTWEG
    division      : SPART
    customer_id   : KUNNR (Sold-to Party)
    order_date    : AUDAT
    req_del_date  : VDATU
    currency      : WAERS
    payment_term  : ZTERM
    """

    def __init__(
        self,
        customer,          # CustomerMaster instance
        sales_org: str,
        dist_channel: str,
        division: str,
        order_type: str = "OR",   # Standard Order
    ):
        self.order_number  = generate_doc_number("sales_order")
        self.order_type    = order_type
        self.sales_org     = sales_org
        self.dist_channel  = dist_channel
        self.division      = division
        self.customer      = customer
        self.order_date    = today()
        self.req_del_date  = future_date(7)
        self.currency      = customer.currency
        self.payment_term  = customer.payment_term
        self.incoterm      = customer.incoterm
        self.status        = "Open"         # VBAK-GBSTK
        self.items: list[SalesOrderItem] = []

    def add_item(
        self,
        material: Material,
        quantity: int,
        plant: str,
        discount_pct: float = 0.05,
    ) -> SalesOrderItem:
        """Add a line item to the sales order (mimics item entry in VA01)."""
        item_no = (len(self.items) + 1) * 10
        item = SalesOrderItem(item_no, material, quantity, plant, discount_pct)
        self.items.append(item)
        return item

    @property
    def total_net_value(self) -> float:
        return sum(i.pricing.net_value for i in self.items)

    @property
    def total_tax(self) -> float:
        return sum(i.pricing.tax_amount for i in self.items)

    @property
    def total_order_value(self) -> float:
        return self.total_net_value + self.total_tax

    def display(self) -> None:
        """Display the full Sales Order (mimics VA03)."""
        print_header(f"Sales Order Display  [T-code: VA03]")

        print("\n  ── Header Data (Table VBAK) ──────────────────────────────────")
        print_field("Sales Order Number (VBELN)", self.order_number)
        print_field("Order Type (AUART)",          f"{self.order_type} – Standard Order")
        print_field("Sales Org / DC / Div",
                    f"{self.sales_org} / {self.dist_channel} / {self.division}")
        print_field("Sold-to Party (KUNNR)",
                    f"{self.customer.customer_id} – {self.customer.name}")
        print_field("Ship-to Party",
                    f"{self.customer.customer_id} – {self.customer.city}")
        print_field("Order Date (AUDAT)",           self.order_date)
        print_field("Requested Delivery (VDATU)",   self.req_del_date)
        print_field("Payment Terms (ZTERM)",
                    f"{self.payment_term} – {PAYMENT_TERMS.get(self.payment_term)}")
        print_field("Incoterms (INCO1)",            self.incoterm)
        print_field("Currency (WAERS)",             self.currency)
        print_field("Net Value (NETWR)",
                    f"{self.currency} {self.total_net_value:,.2f}")
        print_field("Tax Amount (MWST)",
                    f"{self.currency} {self.total_tax:,.2f}")
        print_field("Total Order Value",
                    f"{self.currency} {self.total_order_value:,.2f}")
        print_field("Status (GBSTK)",               self.status)

        for item in self.items:
            print(f"\n  ── Item {item.item_number:04d} (Table VBAP) ──────────────────────────────")
            print_field("  Material (MATNR)",      item.material.material_number)
            print_field("  Description",            item.material.description)
            print_field("  Order Quantity (KWMENG)",
                        f"{item.quantity} {item.material.base_uom}")
            print_field("  Confirmed Qty (BMENG)",
                        f"{item.confirmed_qty} {item.material.base_uom}")
            print_field("  Plant (WERKS)",          f"{item.plant} – {PLANTS[item.plant]['name']}")
            print_field("  Storage Location (LGORT)", item.storage_loc)
            print_field("  ATP Status",             item.atp_message)
            print(f"\n      Pricing Conditions (KONV table):")
            item.pricing.display(indent=6)
            print(f"\n      Schedule Line (Table VBEP):")
            print_field("  Material Avail. Date",  item.material_avail_date, indent=6)
            print_field("  Loading Date",           item.loading_date, indent=6)
            print_field("  Goods Issue Date",       item.goods_issue_date, indent=6)
            print_field("  Confirmed Del. Date",    item.confirmed_del_date, indent=6)

        print_success(
            f"Sales Order {self.order_number} saved with "
            f"{len(self.items)} item(s). "
            f"Total: {self.currency} {self.total_order_value:,.2f}"
        )


# ── Factory function ──────────────────────────────────────────────────────────

def create_sales_order(
    customer,
    materials_data: list[dict],   # [{"material": Material, "qty": int, "plant": str}]
    sales_org: str,
    dist_channel: str,
    division: str,
) -> SalesOrder:
    """
    Simulate Transaction VA01 – Create Sales Order (Standard Order OR).

    Parameters
    ----------
    customer       : CustomerMaster instance
    materials_data : list of dicts with keys 'material', 'qty', 'plant'
    sales_org      : Sales organisation key
    dist_channel   : Distribution channel key
    division       : Division key

    Returns
    -------
    SalesOrder : Saved sales order object
    """
    print_step(2, "Sales Order Creation  [T-code: VA01]")
    print(f"\n  Order Type: OR (Standard Order)")
    print(f"  Sales Area: {sales_org} / {dist_channel} / {division}")
    print(f"  Sold-to Party: {customer.customer_id} – {customer.name}")

    order = SalesOrder(customer, sales_org, dist_channel, division)

    print(f"\n  Entering line items…")
    for entry in materials_data:
        item = order.add_item(
            material     = entry["material"],
            quantity     = entry["qty"],
            plant        = entry["plant"],
            discount_pct = entry.get("discount_pct", 0.05),
        )
        print_field(f"  Item {item.item_number:04d} added",
                    f"{item.material.material_number} – {item.material.description} "
                    f"| Qty: {item.quantity} | Plant: {item.plant}")

    print_step(3, "Availability Check & Delivery Scheduling  [ATP Check]")
    print(f"\n  Running ATP check (Checking Rule A – Individual Requirements)…")
    for item in order.items:
        status_icon = "✓" if item.confirmed_qty == item.quantity else "⚠"
        print(f"    {status_icon}  Item {item.item_number:04d}: {item.atp_message}")
        print_field("     Confirmed Del. Date", item.confirmed_del_date, indent=8)

    order.display()
    return order
