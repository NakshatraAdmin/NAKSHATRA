# -*- coding: utf-8 -*-
from odoo import api, models, fields, _
from odoo.exceptions import ValidationError


class AccountMoveLine(models.Model):
	_inherit = "account.move.line"

	bale_nos = fields.Char(string="Bale Nos(From - To)")
	sale_order_no = fields.Char(string="Sale Order No")
	taga = fields.Float(string="Taga")
	is_total_add_charge = fields.Boolean(string="Is Total Add Charge")
	is_total_less_charge = fields.Boolean(string="Is Total Less Charge")

	@api.onchange('bale_nos')
	def onchange_bale_nos(self):
		result = 0
		if self.bale_nos:
			nums = [int(x.strip()) for x in self.bale_nos.split('-')]
			result = nums[0]

			for n in nums[1:]:
				result -= n
		self.taga = abs(result)
