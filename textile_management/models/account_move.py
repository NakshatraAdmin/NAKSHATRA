# -*- coding: utf-8 -*-
from odoo import api, models, fields, _, Command
from odoo.exceptions import ValidationError
from contextlib import contextmanager


class AccountMove(models.Model):
	_inherit = "account.move"

	broker_id = fields.Many2one("res.partner", string="Broker Name")
	sale_voucher_no = fields.Char(string="Sale Voucher No")
	delivery_challan_no = fields.Char(string="Delivery Challan No")
	order_no = fields.Char(string="Order No")
	delivery_challan_date = fields.Date(string="Delivery Challan Date")
	order_date = fields.Date(string="Order Date")
	commission_type = fields.Selection([
		('per', '%'),
		('qty', 'Qty')
	], 'Commission Type')
	commission = fields.Float(string="Commission Amount")

	transport = fields.Float(string="Transport")
	packing = fields.Float(string="Packing")
	other_amount = fields.Float(string="Others")
	total_add_amount = fields.Float(string="Total Add", compute="_compute_total_add_amount")

	sl_amount = fields.Float(string="SL")
	tp_amount = fields.Float(string="TP")
	second_amount = fields.Float(string="Second")
	cd_per = fields.Float(string="CD(%)")
	cd_amount = fields.Float(string="CD Amt")
	fold_amount = fields.Float(string="Fold")
	other_less_amount = fields.Float(string="Other")
	total_less_amount = fields.Float(string="Total Less", compute="_compute_total_less_amount")

	@api.onchange("partner_id")
	def onchange_party_id(self):
		if self.partner_id:
			self.broker_id = self.partner_id.broker_id.id
			if self.broker_id:
				self.commission_type = self.broker_id.commission_type
				self.commission = self.broker_id.commission_amount if self.broker_id.commission_type == 'per' else self.broker_id.commission_qty

	@api.depends('transport', 'packing', 'other_amount')
	def _compute_total_add_amount(self):
		for move in self:
			move.total_add_amount = move.transport + move.packing + move.other_amount

	@api.depends('sl_amount', 'tp_amount', 'second_amount', 'cd_amount', 'fold_amount' ,'other_less_amount')
	def _compute_total_less_amount(self):
		for move in self:
			move.total_less_amount = abs(move.sl_amount + move.tp_amount + move.second_amount + move.cd_amount + move.fold_amount + move.other_less_amount)

	@api.onchange('cd_per', 'invoice_line_ids', 'invoice_line_ids.price_subtotal')
	def _onchange_cd_amount(self):
		for move in self:
			invoice_line_ids = move.invoice_line_ids - move.invoice_line_ids.filtered(lambda l: l.is_total_add_charge or l.is_total_less_charge)
			move.cd_amount = (sum(invoice_line_ids.mapped('price_subtotal')) * (move.cd_per)) / 100

	def _get_sync_stack(self, container):
		stack, update_containers = super()._get_sync_stack(container)
		_tax_container, invoice_container, misc_container = update_containers()
		moves = invoice_container['records']
		stack.append((81, self._sync_total_addition(moves)))
		return stack, update_containers

	@contextmanager
	def _sync_total_addition(self, moves):
		yield
		for move in moves.filtered(lambda m: m.move_type == 'out_invoice' and m.state == 'draft'):
			account_id = self.env['account.account'].search([('code', '=', '700000'),
															 ('account_type', '=', 'income')], limit=1)
			if not account_id:
				raise ValidationError("Missing Sales Addition Account")
			tax_id = self.env['account.tax']
			if move.line_ids.tax_ids:
				tax_id = move.line_ids.tax_ids[0]
			exits_line = move.line_ids.filtered(lambda x: x.is_total_add_charge == True)
			if move.total_add_amount:
				if not exits_line:
					to_create = {
						'display_type': 'product',
						'is_total_add_charge': True,
						'account_id': account_id.id,
						'name': "Add Charge Lines",
						'balance': -move.total_add_amount,
						'move_id': move.id,
						'price_unit': move.total_add_amount,
						'tax_ids': [Command.set(tax_id.ids)],
					}
					exits_line = self.env['account.move.line'].create([to_create])
				exits_line.write({
					'price_unit': move.total_add_amount,
					'tax_ids': [Command.set(tax_id.ids)]
				})
			else:
				if exits_line:
					exits_line.unlink()

			account_id = self.env['account.account'].search([('code', '=', '710000'),
															 ('account_type', '=', 'income')], limit=1)
			if not account_id:
				raise ValidationError("Missing Sales Subtraction Account")
			exits_line = move.line_ids.filtered(lambda x: x.is_total_less_charge == True)
			if move.total_less_amount:
				if not exits_line:
					to_create = {
						'display_type': 'product',
						'is_total_less_charge': True,
						'account_id': account_id.id,
						'name': "Less Charge Lines",
						'balance': move.total_less_amount,
						'price_unit': -move.total_less_amount,
						'move_id': move.id,
						'tax_ids': [Command.set(tax_id.ids)],
					}
					exits_line = self.env['account.move.line'].create([to_create])
				exits_line.write({
					'price_unit': -move.total_less_amount,
					'tax_ids': [Command.set(tax_id.ids)]
				})
			else:
				if exits_line:
					exits_line.unlink()
