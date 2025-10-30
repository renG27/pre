# -*- coding: utf-8 -*-
from odoo import api, fields, models

class PurchaseRequestLine(models.Model):
    _inherit = "purchase.request.line"

    # Add the new field here
    qty_not_purchased = fields.Float(
        string="Qty Not in RFQ/PO",
        compute="_compute_qty_not_purchased",
        store=True, # Optional: for better performance and filtering
        digits="Product Unit of Measure",
    )

    @api.depends("product_qty", "purchased_qty")
    def _compute_qty_not_purchased(self):
        """Calculates the quantity that has not yet been ordered."""
        for line in self:
            line.qty_not_purchased = line.product_qty - line.purchased_qty

    # 1. Override the purchase_lines field to make it computed
    purchase_lines = fields.Many2many(
        comodel_name="purchase.order.line",
        string="Purchase Order Lines",
        compute="_compute_purchase_lines",
        readonly=True,
    )

    @api.depends("purchase_request_allocation_ids.purchase_line_id")
    def _compute_purchase_lines(self):
        """
        This new compute method populates the 'purchase_lines' field
        by gathering the PO lines from the allocation records.
        """
        for rec in self:
            rec.purchase_lines = rec.purchase_request_allocation_ids.mapped(
                "purchase_line_id"
            )

    @api.depends("purchase_request_allocation_ids.requested_product_uom_qty",
                 "purchase_request_allocation_ids.purchase_line_id.state")
    def _compute_purchased_qty(self):
        """
        Calculates the purchased quantity by summing the quantities from
        the allocation records.
        """
        for line in self:
            purchased_qty = 0.0
            for allocation in line.purchase_request_allocation_ids:
                if allocation.purchase_line_id.state != 'cancel':
                    purchased_qty += allocation.requested_product_uom_qty
            line.purchased_qty = purchased_qty

    @api.depends("purchase_request_allocation_ids.purchase_line_id.state",
                 "purchase_request_allocation_ids.purchase_line_id.order_id.state")
    def _compute_purchase_state(self):
        """
        Calculates the purchase status based on the state of the PO lines
        found through the allocation records.
        """
        for rec in self:
            temp_purchase_state = False
            purchase_lines = rec.purchase_request_allocation_ids.mapped(
                "purchase_line_id"
            )
            if purchase_lines:
                if any(po_line.state == "done" for po_line in purchase_lines):
                    temp_purchase_state = "done"
                elif all(po_line.state == "cancel" for po_line in purchase_lines):
                    temp_purchase_state = "cancel"
                elif any(po_line.state == "purchase" for po_line in purchase_lines):
                    temp_purchase_state = "purchase"
                elif any(po_line.state == "to approve" for po_line in purchase_lines):
                    temp_purchase_state = "to approve"
                elif any(po_line.state == "sent" for po_line in purchase_lines):
                    temp_purchase_state = "sent"
                elif all(
                    po_line.state in ("draft", "cancel") for po_line in purchase_lines
                ):
                    temp_purchase_state = "draft"
            rec.purchase_state = temp_purchase_state