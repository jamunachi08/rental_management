import frappe
from frappe.model.document import Document

class RentalResource(Document):
    def validate(self):
        if frappe.db.get_value("Item", self.item, "is_stock_item"):
            frappe.throw("Billing item must be a non-stock service item")
        if self.resource_type == "Manpower":
            if not self.employee:
                frappe.throw("Employee is required for manpower")
            self.serial_no = None
        else:
            self.employee = None
        for field in ("employee", "serial_no"):
            value = self.get(field)
            if value and frappe.db.exists("Rental Resource", {field: value, "name": ["!=", self.name]}):
                frappe.throw(f"{value} is already registered as a resource")
