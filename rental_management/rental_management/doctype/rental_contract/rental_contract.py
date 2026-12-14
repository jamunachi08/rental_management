import math
import frappe
from frappe.model.document import Document
from frappe.utils import flt, get_datetime
from rental_management.api import find_conflicts

HOURS = {"Hourly": 1, "Daily": 24, "Weekly": 168, "Monthly": 720}

class RentalContract(Document):
    def validate(self):
        # lock resources in a fixed order so two users cannot book at once
        status = {r: frappe.db.get_value("Rental Resource", r, "status", for_update=True)
                  for r in sorted({d.resource for d in self.lines})}
        seen = []
        for d in self.lines:
            start, end = get_datetime(d.from_datetime), get_datetime(d.to_datetime)
            if end <= start:
                frappe.throw(f"Row {d.idx}: end must be after start")
            if status[d.resource] != "Active":
                frappe.throw(f"Row {d.idx}: {d.resource} is {status[d.resource]}")
            if any(r == d.resource and s < end and e > start for r, s, e in seen):
                frappe.throw(f"Row {d.idx}: overlaps another row")
            seen.append((d.resource, start, end))
            clash = find_conflicts(d.resource, start, end, self.name, lock=True)
            if clash:
                frappe.throw(f"Row {d.idx}: {d.resource} is booked on {clash[0]}")
            res = frappe.get_cached_doc("Rental Resource", d.resource)
            d.rate = flt(d.rate) or flt(res.get(d.rate_basis.lower() + "_rate"))
            d.overtime_rate = flt(d.overtime_rate) or flt(res.overtime_rate)
            if d.rate <= 0:
                frappe.throw(f"Row {d.idx}: no {d.rate_basis} rate")
            # hourly lines are billed from timesheets
            hours = (end - start).total_seconds() / 3600
            d.qty = 0 if d.rate_basis == "Hourly" else math.ceil(hours / HOURS[d.rate_basis])
            d.amount = d.qty * d.rate
        self.total = sum(flt(d.amount) for d in self.lines)

    def on_cancel(self):
        if any(d.sales_invoice for d in self.lines):
            frappe.throw("Cancel or delete the sales invoice first")
