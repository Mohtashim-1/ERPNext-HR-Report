import frappe
from frappe.utils import cint, getdate
from datetime import date as dt
import calendar

def uncheck_absent_checkbox_when_mark_leave_is_checked(doc, method):
    for i in doc.table1:
        if i.mark_leave == 1:
            i.absent = 0
            doc.total_absents -= 1
        elif i.custom_adjustment_leave == 1:
            i.absent = 0
            doc.total_absents -= 1


def handle_security_guard_joining_date(doc, method):
    """
    For Security Guards and Gate Keepers:
    - Days before date of joining in the attendance period → count toward manual_absent; unmark as absent on the grid.
    - Days after relieving date until period end → same (mirror of pre-join), when relieving date is set on Employee.
    """
    if not doc.employee:
        return

    designation = frappe.db.get_value("Employee", doc.employee, "designation")

    if designation not in ["Security Guard", "GATE KEEPER"]:
        return

    if not hasattr(doc, "month") or not hasattr(doc, "year"):
        return

    emp_dates = frappe.db.get_value(
        "Employee",
        doc.employee,
        ["date_of_joining", "relieving_date"],
        as_dict=True,
    )
    if not emp_dates:
        return

    joining_date = getdate(emp_dates.date_of_joining) if emp_dates.date_of_joining else None
    relieving_date = getdate(emp_dates.relieving_date) if emp_dates.relieving_date else None

    if not joining_date and not relieving_date:
        return

    hr_settings = frappe.get_single("V HR Settings")

    def get_month_no(month_name):
        months = {
            "January": 1, "February": 2, "March": 3, "April": 4,
            "May": 5, "June": 6, "July": 7, "August": 8,
            "September": 9, "October": 10, "November": 11, "December": 12,
        }
        return months.get(month_name, 1)

    month = get_month_no(doc.month)
    year = int(doc.year)
    _, num_days = calendar.monthrange(year, month)
    first_day = dt(year, month, 1)
    last_day = dt(year, month, num_days)

    if hr_settings.period_from != 1:
        if month == 1:
            temp_month = 12
        else:
            temp_month = month - 1
        first_day = dt(year, temp_month, int(hr_settings.period_from))
        last_day = dt(year, month, int(hr_settings.period_to))

    first_day = getdate(first_day)
    last_day = getdate(last_day)

    if not cint(getattr(doc, "use_manual_absent", None)):
        pre_join_days = 0
        if joining_date and joining_date > first_day:
            pre_join_days = (joining_date - first_day).days

        post_relieve_days = 0
        if relieving_date and last_day > relieving_date:
            post_relieve_days = (last_day - relieving_date).days

        doc.manual_absent = pre_join_days + post_relieve_days

    if not hasattr(doc, "total_absents") or doc.total_absents is None:
        doc.total_absents = 0

    for row in doc.table1:
        if not row.date:
            continue

        row_date = getdate(row.date)

        if joining_date and row_date < joining_date and row.absent == 1:
            row.absent = 0
            if doc.total_absents > 0:
                doc.total_absents -= 1

        if relieving_date and row_date > relieving_date and row.absent == 1:
            row.absent = 0
            if doc.total_absents > 0:
                doc.total_absents -= 1


