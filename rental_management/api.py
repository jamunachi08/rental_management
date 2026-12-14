import frappe
from frappe.utils import flt, getdate


def find_conflicts(resource, start, end, exclude=None, lock=False):
    sql = """select c.name from `tabRental Contract Line` l
        join `tabRental Contract` c on c.name = l.parent
        where l.resource=%s and c.docstatus=1 and c.name!=%s
        and l.from_datetime < %s and l.to_datetime > %s"""
    return frappe.db.sql(sql + (" for update" if lock else ""),
                         (resource, exclude or "", end, start), pluck=True)


@frappe.whitelist()
def get_availability(from_datetime, to_datetime, resource_type=None):
    frappe.has_permission("Rental Resource", "read", throw=True)
    filters = {"status": "Active"}
    if resource_type:
        filters["resource_type"] = resource_type
    names = frappe.get_list("Rental Resource", filters=filters, pluck="name", limit_page_length=0)
    return [n for n in names if not find_conflicts(n, from_datetime, to_datetime)]


@frappe.whitelist(methods=["POST"])
def make_invoice(contract):
    doc = frappe.get_doc("Rental Contract", contract, for_update=True)
    doc.check_permission("write")
    frappe.has_permission("Sales Invoice", "create", throw=True)
    if doc.docstatus != 1:
        frappe.throw("Submit the contract first")
    items, lines, sheets = [], [], set()
    for d in doc.lines:
        item = frappe.db.get_value("Rental Resource", d.resource, "item")
        def add(qty, rate, label):
            items.append({"item_code": item, "qty": qty, "rate": rate,
                          "description": f"{d.resource}: {label} ({doc.name})"})
        if d.rate_basis != "Hourly" and not d.sales_invoice:
            add(d.qty, d.rate, f"{d.rate_basis} hire")
            lines.append(d.name)
        rows = frappe.db.sql("""select name, hours, overtime_hours from `tabRental Timesheet`
            where contract=%s and resource=%s and docstatus=1 and ifnull(sales_invoice,'')=''
            and work_date between %s and %s for update""",
            (doc.name, d.resource, getdate(d.from_datetime), getdate(d.to_datetime)), as_dict=True)
        rows = [r for r in rows if r.name not in sheets]
        normal = sum(flt(r.hours) for r in rows) if d.rate_basis == "Hourly" else 0
        overtime = sum(flt(r.overtime_hours) for r in rows)
        if overtime and not flt(d.overtime_rate):
            frappe.throw(f"Set an overtime rate for {d.resource}")
        if normal:
            add(normal, d.rate, "hours")
        if overtime:
            add(overtime, d.overtime_rate, "overtime")
        if normal or overtime:
            sheets.update(r.name for r in rows)
    if not items:
        frappe.throw("Nothing left to invoice")
    invoice = frappe.get_doc({"doctype": "Sales Invoice", "customer": doc.customer,
                              "company": doc.company, "items": items}).insert()
    for name in lines:
        frappe.db.set_value("Rental Contract Line", name, "sales_invoice", invoice.name)
    for name in sheets:
        frappe.db.set_value("Rental Timesheet", name, "sales_invoice", invoice.name)
    return invoice.name


def release_invoice(invoice, method=None):
    for doctype in ("Rental Contract Line", "Rental Timesheet"):
        frappe.db.set_value(doctype, {"sales_invoice": invoice.name}, "sales_invoice", None)
