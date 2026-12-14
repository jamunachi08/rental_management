import frappe
from frappe.model.document import Document
from frappe.utils import flt, getdate

class RentalTimesheet(Document):
    def validate(self):
        total = flt(self.hours) + flt(self.overtime_hours)
        if flt(self.hours) < 0 or flt(self.overtime_hours) < 0 or not 0 < total <= 24:
            frappe.throw("Total hours must be between 0 and 24, with no negatives")
        contract = frappe.get_doc("Rental Contract", self.contract)
        day = getdate(self.work_date)
        if contract.docstatus != 1 or not any(
            d.resource == self.resource
            and getdate(d.from_datetime) <= day <= getdate(d.to_datetime)
            for d in contract.lines
        ):
            frappe.throw("Resource is not hired on this submitted contract on that date")
        frappe.db.get_value("Rental Resource", self.resource, "name", for_update=True)
        if frappe.db.sql("""select name from `tabRental Timesheet`
                where resource=%s and work_date=%s and docstatus=1 and name!=%s for update""",
                (self.resource, day, self.name)):
            frappe.throw("A timesheet already exists for this resource and date")

    def before_cancel(self):
        if self.sales_invoice:
            frappe.throw("Cancel or delete the sales invoice first")
