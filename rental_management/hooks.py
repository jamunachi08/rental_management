app_name = "rental_management"
app_title = "Rental Management"
app_publisher = "Your Company"
app_description = "Machinery and manpower rental"
app_email = "admin@example.com"
app_license = "MIT"
required_apps = ["erpnext"]
doc_events = {"Sales Invoice": {
    "on_cancel": "rental_management.api.release_invoice",
    "on_trash": "rental_management.api.release_invoice",
}}
