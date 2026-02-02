# -*- coding: utf-8 -*-
{
    "name": "Textile Report",
    "version": "19.0.0.0",
    "category": "Production",
    "license": "OPL-1",
    'summary': '',
    "description": """
    """,
    'author': 'Nakshatra Solutions',
    "url": "https://www.nakshatrainfo.com",
    "depends": ["textile_management"],
    "data": [
        "security/ir.model.access.csv",
        "views/partner_ledger.xml",
        "views/menu.xml",
        "views/sales_invoice_analysis_report.xml",
        "wizard/broker_wise_commission_report.xml",
    ],
    'installable': True,
    'auto_install': False,
}
