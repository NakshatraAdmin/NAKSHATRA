# -*- coding: utf-8 -*-
from odoo import api, models, fields, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
	_inherit = "res.partner"

	broker_id = fields.Many2one("res.partner", string="Broker Name",
								domain=[('customer_type', '=', 'broker')])
	commission_type = fields.Selection([
		('per', '%'),
		('qty', 'Qty')
	], 'Commission Type', default="per")
	commission_amount = fields.Float(string="Commission Amount")
	commission_qty = fields.Float(string="Commission Qty")
	customer_type = fields.Selection([
		('party', 'Party'),
		('broker', 'Broker'),
	], 'Customer Type')
