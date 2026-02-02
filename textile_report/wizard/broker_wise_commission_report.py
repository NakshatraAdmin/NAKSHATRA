# -*- coding: utf-8 -*-
import io
import base64
import xlsxwriter
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class BrokerWiseCommissionReportWizard(models.TransientModel):
    _name = 'broker.wise.commission.report.wizard'
    _description = 'Broker Wise Commission Report Wizard'

    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    file_data = fields.Binary("File")
    file_name = fields.Char("File Name")

    @api.constrains('start_date', 'end_date')
    def _check_date_range(self):
        for rec in self:
            if rec.start_date and rec.end_date and rec.start_date > rec.end_date:
                raise ValidationError(
                    _("End Date must be greater than or equal to Start Date.")
                )

    def get_fettling_data(self):
        domain = [('state', '=', 'posted'),('move_type', 'in', 'out_invoice')]
        if self.start_date:
            domain.append(('invoice_date', '>=', self.start_date))
        if self.end_date:
            domain.append(('invoice_date', '<=', self.end_date))

        move = self.env['account.move'].search(domain, order='date')
        if not move:
            raise ValidationError(_('No data found!'))
        return move

    def action_print_xlsx_report(self):
        move_ids = self.get_fettling_data()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Broker Sales Report (All Items)')

        header = workbook.add_format({
            'bold': True,
        })
        right = workbook.add_format({'align': 'right', 'num_format': '0.00'})
        percent_format = workbook.add_format({'align': 'right', 'num_format': '0%'})

        date_format = workbook.add_format({
            'align': 'center',
            'num_format': 'dd/mm/yyyy'
        })
        total_bottom = workbook.add_format({
            'bold': True,
            'align': 'right'
        })


        title_format = workbook.add_format({
            'bold': True,
            'align': 'center'
        })
        if self.start_date and self.end_date:
            date_text = '%s to %s' % (
                self.start_date.strftime('%d-%b-%y'),
                self.end_date.strftime('%d-%b-%y')
            )
        elif self.start_date:
            date_text = 'From %s' % self.start_date.strftime('%d-%b-%y')
        elif self.end_date:
            date_text = 'Up to %s' % self.end_date.strftime('%d-%b-%y')
        else:
            date_text = ' '

        sheet.write('A1', 'Brokerwise Details Of All Items', title_format)
        sheet.merge_range('B1:Q1', date_text, title_format)

        header_row = 1
        headers = [
            'Inv No.', 'Date', 'Party Name',
            'Basic Amount', 'CGST', 'SGST', 'IGST', 'Bill Amt', 'Rec. Date', 'Rec Amt.',
            'CreditNote Amt', 'Broker', 'Per (%)', 'Qty', 'Sales Comm', 'Voucher Type', 'Ledger Name'
        ]
        for col, name in enumerate(headers):
            sheet.write(header_row, col, name, header)

        basic_amt = 0
        bill_amt = 0
        rec_amt = 0
        total_qty = 0
        total_per = 0
        total_sale_comm = 0
        total_igst = 0
        total_cgst = 0
        total_sgst = 0
        row = header_row + 1

        for move_id in move_ids:
            base_lines, _tax_lines = move_id._get_rounded_base_and_tax_lines()
            tax_totals = self.env['account.tax']._get_tax_totals_summary(
                base_lines=base_lines,
                currency=move_id.currency_id,
                company=move_id.company_id,
                cash_rounding=move_id.invoice_cash_rounding_id,
            )
            igst = 0
            cgst = 0
            sgst = 0
            if tax_totals and tax_totals['subtotals']:
                for tax_line in tax_totals['subtotals'][0]['tax_groups']:
                    if tax_line['group_name'] == 'CGST':
                        cgst = tax_line['tax_amount']
                        total_cgst += cgst
                    if tax_line['group_name'] == 'IGST':
                        igst = tax_line['tax_amount']
                        total_igst += igst
                    if tax_line['group_name'] == 'SGST/UTGST':
                        sgst = tax_line['tax_amount']
                        total_sgst += sgst

            credit_note_id = self.env['account.move'].search(
                [('move_type', '=', 'out_refund'), ('reversed_entry_id', '=', move_id.id), ('state', '=', 'posted')])
            credit_note_total = sum(credit_note_id.mapped('amount_total'))
            rec_amt_line = move_id.amount_total - move_id.amount_residual
            rec_amt += rec_amt_line
            basic_amt += move_id.amount_untaxed
            bill_amt += move_id.amount_total
            sale_comm = 0.0

            if move_id.commission_type == 'qty':
                total_qty += move_id.commission or 0.0

            elif move_id.commission_type == 'per':
                total_per += move_id.commission or 0.0


            sheet.write(row, 0, move_id.name or '')
            sheet.write(row, 1, move_id.invoice_date or '', date_format)
            sheet.write(row, 2, move_id.partner_id.name or '')
            sheet.write(row, 3, move_id.amount_untaxed or 0, right)
            sheet.write(row, 4, cgst)
            sheet.write(row, 5, sgst)
            sheet.write(row, 6, igst)
            sheet.write(row, 7, move_id.amount_total or 0, right)
            sheet.write(row, 8, '')
            sheet.write(row, 9, rec_amt_line or 0, right)
            sheet.write(row, 10, credit_note_total or 0, right)
            sheet.write(row, 11, move_id.broker_id.name or '')
            if move_id.commission_type == 'per':
                sheet.write(row, 12, (move_id.commission or 0) / 100, percent_format)
                sale_comm = (move_id.amount_untaxed * move_id.commission) / 100
                sheet.write(row, 14, sale_comm or '')
            if move_id.commission_type == 'qty':
                sheet.write(row, 13, move_id.commission or 0, right)
                valid_lines = move_id.invoice_line_ids.filtered(
                    lambda l: not l.is_total_add_charge and not l.is_total_less_charge
                )
                total_line_qty = sum(valid_lines.mapped('quantity'))
                sale_comm = move_id.commission * total_line_qty
                sheet.write(row, 14, sale_comm or 0, right)
            total_sale_comm += sale_comm
            sheet.write(row, 15, '')
            sheet.write(row, 16, '')
            row += 1
        sheet.write(row, 2, 'Total', header)
        sheet.write(row, 3, basic_amt, total_bottom)
        sheet.write(row, 4, total_cgst, total_bottom)
        sheet.write(row, 5, total_sgst, total_bottom)
        sheet.write(row, 6, total_igst, total_bottom)
        sheet.write(row, 7, bill_amt, total_bottom)
        sheet.write(row, 9, rec_amt, total_bottom)
        sheet.write(row, 12, total_per, total_bottom)
        sheet.write(row, 13, total_qty, total_bottom)
        sheet.write(row, 14, total_sale_comm, total_bottom)
        row += 1
        sheet.write(row, 0, 'Total Sales Value:', header)
        sheet.write(row, 1, basic_amt, total_bottom)
        sheet.write(row, 2, 'Sales Commission:', header)
        sheet.write(row, 3, total_sale_comm, total_bottom)
        row += 1
        sheet.write(row, 0, 'Total Receipt Value:', header)
        sheet.write(row, 1, rec_amt, total_bottom)

        sheet.set_column('A:A', 24)
        sheet.set_column('B:B', 16)
        sheet.set_column('C:C', 24)

        workbook.close()
        output.seek(0)

        self.file_data = base64.b64encode(output.read())
        self.file_name = 'Broker_Wise_Commission_Report.xlsx'

        return {
            'type': 'ir.actions.act_url',
            'url': (
                       '/web/content/?model=broker.wise.commission.report.wizard'
                       '&id=%s&field=file_data&filename=%s&download=true'
                   ) % (self.id, self.file_name),
            'target': 'self',
        }
