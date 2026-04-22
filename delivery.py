"""
delivery.py - Outbound Delivery & Goods Issue (VL01N / VL02N / VL09)
======================================================================
Course  : SAP DATA/Analytics Engineering (C_BCBDC) - KIIT
T-codes : VL01N (Create Delivery), VL02N (Change), VL03N (Display),
          VL09  (Goods Issue – PGI)
Tables  : LIKP (Delivery Header), LIPS (Delivery Items),
          MKPF (Material Document Header), MSEG (Material Document Segments)

O2C Steps 4 & 5:
  Step 4 – Outbound Delivery creation from Sales Order
  Step 5 – Post Goods Issue (PGI) → stock reduced, cost of goods sold posted
"""

from utils import (
    generate_doc_number, today, future_date,
    print_header, print_step, print_field, print_success, print_warning,
    PLANTS
)


# ── Delivery Item ─────────────────────────────────────────────────────────────

class DeliveryItem:
    """
    Represents a single delivery line (Table LIPS).

    Key LIPS fields
    ---------------
    POSNR   : Item number
    MATNR   : Material
    LGMNG   : Actual quantity delivered
    VRKME   : Sales unit
    WERKS   : Plant
    LGORT   : Storage location
    VGBEL   : Source document (Sales Order number)
    VGPOS   : Source document item
    """

    def __init__(self, sales_order_item, delivery_qty: int = None):
        self.item_number    = sales_order_item.item_number
        self.material       = sales_order_item.material
        self.so_item        = sales_order_item
        self.plant          = sales_order_item.plant
        self.storage_loc    = sales_order_item.storage_loc
        self.so_number      = None   # set by parent DeliveryDocument
        self.so_item_number = sales_order_item.item_number

        # Delivery quantity defaults to ATP-confirmed quantity
        self.delivery_qty   = delivery_qty or sales_order_item.confirmed_qty
        self.picked_qty     = 0           # After Warehouse Management picking
        self.goods_issued   = False
        self.batch          = f"B{self.material.material_number}-001"  # Batch number
        self.weight_gross   = self.material.gross_weight * self.delivery_qty
        self.weight_net     = self.material.net_weight  * self.delivery_qty

    def __repr__(self):
        return (f"DeliveryItem(mat={self.material.material_number!r}, "
                f"qty={self.delivery_qty})")


# ── Delivery Document ─────────────────────────────────────────────────────────

class DeliveryDocument:
    """
    Outbound Delivery document (Tables LIKP + LIPS).

    Key LIKP header fields
    ----------------------
    VBELN   : Delivery number (80XXXXXX)
    VSTEL   : Shipping point
    KUNNR   : Ship-to party
    LFDAT   : Delivery date
    KODAT   : Picking date
    WADAT   : Goods issue date (planned)
    WADAT_IST: Goods issue date (actual – set on PGI)
    WBSTK   : Goods movement status
    KOSTK   : Picking status
    """

    def __init__(self, sales_order, shipping_point: str = "1000"):
        self.delivery_number  = generate_doc_number("delivery")
        self.sales_order      = sales_order
        self.shipping_point   = shipping_point
        self.ship_to_party    = sales_order.customer.customer_id
        self.ship_to_name     = sales_order.customer.name
        self.delivery_date    = sales_order.items[0].confirmed_del_date if sales_order.items else future_date(5)
        self.picking_date     = future_date(3)
        self.goods_issue_date_planned = future_date(4)
        self.goods_issue_date_actual  = None   # filled after PGI
        self.created_on       = today()

        # Status flags
        self.picking_status   = "Not Started"   # KOSTK
        self.pgi_status       = "Not Performed"  # WBSTK
        self.overall_status   = "Open"           # GBSTK

        # Material document (created on PGI)
        self.material_doc_number = None

        # Build delivery items from sales order
        self.items: list[DeliveryItem] = []
        for so_item in sales_order.items:
            if so_item.confirmed_qty > 0:
                dl_item = DeliveryItem(so_item)
                dl_item.so_number = sales_order.order_number
                self.items.append(dl_item)

    # ── Picking ───────────────────────────────────────────────────────────────

    def perform_picking(self) -> None:
        """
        Simulate Transfer Order (Warehouse Management) picking.
        T-code: LT0A (Create Transfer Order for Delivery)
        """
        print(f"\n  Initiating Warehouse Picking for Delivery {self.delivery_number}…")
        for item in self.items:
            item.picked_qty = item.delivery_qty    # All items fully picked
            print_field(
                f"    Item {item.item_number:04d} Picked",
                f"{item.picked_qty} {item.material.base_uom} "
                f"from Storage Loc {item.storage_loc} | Batch: {item.batch}"
            )
        self.picking_status = "Completed"
        print_success(f"Picking completed for Delivery {self.delivery_number}")

    # ── Post Goods Issue ──────────────────────────────────────────────────────

    def post_goods_issue(self) -> str:
        """
        Simulate Post Goods Issue (PGI).

        Effects in SAP:
          1. Stock reduced (Movement Type 601 – GI for Delivery)
          2. Material document created (Table MKPF / MSEG)
          3. Cost of Goods Sold (COGS) accounting document created
          4. Delivery status set to 'Goods Issue Posted'
          5. Sales Order schedule line status updated
        """
        if self.pgi_status == "Goods Issue Posted":
            print_warning("PGI already posted for this delivery.")
            return self.material_doc_number

        self.material_doc_number   = generate_doc_number("fi_document")
        self.goods_issue_date_actual = today()
        self.pgi_status              = "Goods Issue Posted"
        self.overall_status          = "Completed"

        print(f"\n  Posting Goods Issue (Movement Type 601)…")
        for item in self.items:
            item.goods_issued = True
            print_field(
                f"    Item {item.item_number:04d}",
                f"Material {item.material.material_number} | "
                f"Qty: {item.delivery_qty} {item.material.base_uom} | "
                f"Plant: {item.plant} | SLoc: {item.storage_loc}"
            )
        return self.material_doc_number

    # ── Display ───────────────────────────────────────────────────────────────

    def display(self) -> None:
        """Display the Delivery Document (mimics VL03N)."""
        print_header(f"Outbound Delivery Display  [T-code: VL03N]")

        print("\n  ── Header Data (Table LIKP) ──────────────────────────────────")
        print_field("Delivery Number (VBELN)",         self.delivery_number)
        print_field("Source Sales Order (VGBEL)",      self.sales_order.order_number)
        print_field("Ship-to Party (KUNNR)",
                    f"{self.ship_to_party} – {self.ship_to_name}")
        print_field("Shipping Point (VSTEL)",           self.shipping_point)
        print_field("Delivery Date (LFDAT)",            self.delivery_date)
        print_field("Picking Date (KODAT)",             self.picking_date)
        print_field("Planned GI Date (WADAT)",          self.goods_issue_date_planned)
        print_field("Actual GI Date (WADAT_IST)",
                    self.goods_issue_date_actual or "Not yet posted")
        print_field("Picking Status (KOSTK)",           self.picking_status)
        print_field("PGI Status (WBSTK)",               self.pgi_status)
        print_field("Overall Status (GBSTK)",           self.overall_status)
        if self.material_doc_number:
            print_field("Material Document (MKPF)",     self.material_doc_number)

        print(f"\n  Total Gross Weight : "
              f"{sum(i.weight_gross for i in self.items):,.3f} kg")
        print(f"  Total Net Weight   : "
              f"{sum(i.weight_net for i in self.items):,.3f} kg")

        for item in self.items:
            print(f"\n  ── Delivery Item {item.item_number:04d} (Table LIPS) ─────────────────────")
            print_field("  Material (MATNR)",       item.material.material_number)
            print_field("  Description",             item.material.description)
            print_field("  Delivery Qty (LGMNG)",
                        f"{item.delivery_qty} {item.material.base_uom}")
            print_field("  Picked Qty",
                        f"{item.picked_qty} {item.material.base_uom}")
            print_field("  Batch (CHARG)",           item.batch)
            print_field("  Plant (WERKS)",
                        f"{item.plant} – {PLANTS[item.plant]['name']}")
            print_field("  Storage Loc (LGORT)",     item.storage_loc)
            print_field("  Ref. SO Item (VGPOS)",
                        f"{item.so_number} / {item.so_item_number:04d}")
            print_field("  Goods Issued",
                        "✓ Yes" if item.goods_issued else "✗ No")

        print_success(
            f"Delivery {self.delivery_number} – Status: {self.overall_status}"
        )

    def __repr__(self):
        return (f"DeliveryDocument(num={self.delivery_number!r}, "
                f"status={self.pgi_status!r})")


# ── Factory functions ─────────────────────────────────────────────────────────

def create_delivery(sales_order) -> DeliveryDocument:
    """
    Simulate T-code VL01N – Create Outbound Delivery.

    Automatically derives delivery data from the Sales Order.
    """
    print_step(4, "Outbound Delivery Creation  [T-code: VL01N]")
    print(f"\n  Creating delivery from Sales Order {sales_order.order_number}…")
    print_field("  Ship-to Party",
                f"{sales_order.customer.customer_id} – {sales_order.customer.name}")
    print_field("  Shipping Point", "1000 – Shipping Point Hamburg")

    delivery = DeliveryDocument(sales_order)

    print_field("  Delivery Number Assigned", delivery.delivery_number)
    print(f"\n  Delivery Items:")
    for item in delivery.items:
        print_field(
            f"    Item {item.item_number:04d}",
            f"{item.material.material_number} – {item.material.description} "
            f"| Qty: {item.delivery_qty} {item.material.base_uom}"
        )

    # Simulate picking
    delivery.perform_picking()
    print_success(
        f"Outbound Delivery {delivery.delivery_number} created successfully."
    )
    return delivery


def post_goods_issue(delivery: DeliveryDocument) -> str:
    """
    Simulate T-code VL09 / VL02N → Post Goods Issue (PGI).

    Returns the Material Document number generated by PGI.
    """
    print_step(5, "Post Goods Issue (PGI)  [T-code: VL09]")
    print(f"\n  Processing PGI for Delivery {delivery.delivery_number}…")
    print(f"  Movement Type : 601 – Goods Issue for Delivery")
    print(f"  Special Stock : (none – standard stock)")

    mat_doc = delivery.post_goods_issue()

    print(f"\n  ── Accounting Impact (Movement Type 601) ─────────────────────")
    print_field("  Material Document No.",  mat_doc)
    print_field("  Debit  – COGS Account",  "500000 – Cost of Goods Sold")
    print_field("  Credit – Inventory Acct","310000 – Finished Goods Inventory")
    print_field("  Posting Date",           today())

    delivery.display()
    print_success(
        f"PGI posted. Material Document {mat_doc} created. "
        f"Stock reduced. COGS recognised."
    )
    return mat_doc
