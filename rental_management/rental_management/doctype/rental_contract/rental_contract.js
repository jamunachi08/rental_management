frappe.ui.form.on("Rental Contract", {
    refresh(frm) {
        if (frm.doc.docstatus !== 1) return;
        frm.add_custom_button(__("Create Invoice"), () => frappe.call({
            method: "rental_management.api.make_invoice",
            args: { contract: frm.doc.name },
            freeze: true,
            callback: (r) => r.message && frappe.set_route("Form", "Sales Invoice", r.message),
        }));
    },
});
