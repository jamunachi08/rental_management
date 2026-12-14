# Rental Management (ERPNext v15 and v16)

Install on a test site first:

    cp -r rental_management ~/frappe-bench/apps/
    cd ~/frappe-bench
    ./env/bin/pip install -e apps/rental_management
    ls -1 apps > sites/apps.txt
    bench --site yoursite install-app rental_management
    bench build --app rental_management && bench restart

Use: create a non-stock service Item, then Rental Resources (machine or worker),
then submit a Rental Contract, enter Timesheets, and press Create Invoice.
Review taxes on the draft invoice before submitting it.

Billing: day/week/month = started units (month = 30 days), billed once for the
whole line. Hourly and overtime come from submitted timesheets.
