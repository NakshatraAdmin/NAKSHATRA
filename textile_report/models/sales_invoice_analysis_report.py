# -*- coding: utf-8 -*-
from odoo import fields, models, tools


class MachineShopReport(models.Model):
    _name = "sales.invoice.analysis.report"
    _description = "Sales Invoice Analysis Report"
    _auto = False
    _rec_name = "date"
    _order = "date desc"

    # ================= DIMENSIONS =================
    date = fields.Date(readonly=True)
    delivery_challan_date = fields.Date(readonly=True)
    order_date = fields.Date(readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)

    move_id = fields.Many2one("account.move", readonly=True)
    partner_id = fields.Many2one("res.partner", readonly=True, string="Party Name")
    broker_id = fields.Many2one("res.partner", readonly=True)

    product_id = fields.Many2one("product.product", string="Stock Item", readonly=True)
    account_id = fields.Many2one("account.account", string="Account", readonly=True)
    line_description = fields.Char(string="Description")
    commission_type = fields.Selection([
        ('per', '%'),
        ('qty', 'Qty')
    ], 'Commission Type', readonly=True)
    taga = fields.Float(string="Taga", readonly=True)
    is_total_add_charge = fields.Boolean(string="Is Total Add Charge", readonly=True)
    is_total_less_charge = fields.Boolean(string="Is Total Less Charge", readonly=True)
    quantity = fields.Float(readonly=True, string="Meters")
    debit = fields.Float(readonly=True)
    credit = fields.Float(readonly=True)
    price_unit = fields.Float(readonly=True, string="Rate/Mtr")
    subtotal = fields.Float(readonly=True)
    total = fields.Float(readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)

        self.env.cr.execute("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT
                    row_number() OVER () AS id,

                    am.invoice_date                      AS date,
                    am.delivery_challan_date             AS delivery_challan_date,
                    am.order_date                        AS order_date,

                    am.company_id                        AS company_id,
                    am.id                                AS move_id,

                    am.partner_id                        AS partner_id,
                    am.broker_id                         AS broker_id,

                    aml.product_id                       AS product_id,
                    aml.account_id                       AS account_id,
                    aml.debit                            AS debit,
                    aml.credit                           AS credit,

                    aml.name                             AS line_description,

                    am.commission_type                  AS commission_type,
                    aml.taga                             AS taga,

                    aml.is_total_add_charge              AS is_total_add_charge,
                    aml.is_total_less_charge             AS is_total_less_charge,

                    aml.quantity                         AS quantity,
                    aml.price_unit                       AS price_unit,
                    aml.price_subtotal                   AS subtotal,
                    aml.price_total                      AS total

                FROM account_move_line aml
                JOIN account_move am ON am.id = aml.move_id

                WHERE am.move_type = 'out_invoice'
                  AND am.state = 'posted'
            )
        """ % self._table)
