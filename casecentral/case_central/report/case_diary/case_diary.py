# Copyright (c) 2026, 4C Solutions and contributors
# For license information, please see license.txt

import json
import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"label": _("Previous Date"), "fieldname": "business_on_date", "fieldtype": "Date", "width": 110},
		{"label": _("Hearing Date"), "fieldname": "hearing_date", "fieldtype": "Date", "width": 110},
		{"label": _("Court Number and Judge"), "fieldname": "court_number_and_judge", "fieldtype": "Data", "width": 180},
		{"label": _("ID"), "fieldname": "case_id", "fieldtype": "Link", "options": "Case", "width": 140},
		{"label": _("Case Title"), "fieldname": "case_title", "fieldtype": "Data", "width": 240},
		{"label": _("Case Stage"), "fieldname": "case_stage", "fieldtype": "Link", "options": "Case Stage", "width": 140},
		{"label": _("Next Purpose"), "fieldname": "purpose_of_hearing", "fieldtype": "Data", "width": 180},
		{"label": _("Next Hearing Date"), "fieldname": "next_hearing_date", "fieldtype": "Date", "width": 130},
		{"label": _("Assigned To"), "fieldname": "assigned_to", "fieldtype": "Data", "width": 160},
	]


def get_data(filters):
	from_date = filters.get("from_date")
	to_date = filters.get("to_date")
	if not from_date or not to_date:
		return []

	ch = frappe.qb.DocType("Case History")
	case = frappe.qb.DocType("Case")

	query = (
		frappe.qb.from_(ch)
		.inner_join(case)
		.on(case.name == ch.parent)
		.select(
			ch.business_on_date,
			ch.hearing_date,
			case.court_number_and_judge,
			case.name.as_("case_id"),
			case.case_title,
			case.registration_number,
			case.case_stage,
			ch.purpose_of_hearing,
		)
		.where(ch.hearing_date.between(from_date, to_date))
		.orderby(ch.hearing_date)
	)

	if services := _parse_multi_filter(filters.get("service")):
		query = query.where(case.service.isin(services))

	if case_stages := _parse_multi_filter(filters.get("case_stage")):
		query = query.where(case.case_stage.isin(case_stages))

	rows = query.run(as_dict=True)
	if not rows:
		return []

	next_hearing_map = _get_next_hearing_map(rows)
	task_assign_map, user_name_map = _get_task_assignment_maps(rows)

	result = []
	for row in rows:
		task_subject = _build_task_subject(row.case_id, row.hearing_date)
		assigned_user = task_assign_map.get(task_subject, "") if task_subject else ""

		result.append(
			{
				"business_on_date": row.business_on_date,
				"hearing_date": row.hearing_date,
				"court_number_and_judge": row.court_number_and_judge,
				"case_id": row.case_id,
				"case_title": f"{row.case_title or ''}\n{row.registration_number or ''}",
				"case_stage": row.case_stage,
				"purpose_of_hearing": row.purpose_of_hearing,
				"next_hearing_date": next_hearing_map.get((row.case_id, row.hearing_date), ""),
				"assigned_to": user_name_map.get(assigned_user, assigned_user),
			}
		)

	return result


def _parse_multi_filter(value):
	if not value:
		return []
	if isinstance(value, str):
		return [v.strip() for v in value.split(",") if v.strip()]
	return list(value)


def _build_task_subject(case_id, hearing_date):
	if not hearing_date:
		return None
	formatted_hearing_date = frappe.utils.formatdate(hearing_date).replace("-", "")
	return f"{case_id}-Hearing-{formatted_hearing_date}"


def _get_next_hearing_map(rows):
	case_ids = list({row.case_id for row in rows if row.case_id})
	hearing_dates = list({row.hearing_date for row in rows if row.hearing_date})
	if not case_ids or not hearing_dates:
		return {}

	ch = frappe.qb.DocType("Case History")
	next_rows = (
		frappe.qb.from_(ch)
		.select(ch.parent, ch.business_on_date, ch.hearing_date)
		.where(ch.parent.isin(case_ids))
		.where(ch.business_on_date.isin(hearing_dates))
		.run(as_dict=True)
	)

	next_hearing_map = {}
	for nr in next_rows:
		key = (nr.parent, nr.business_on_date)
		if key not in next_hearing_map and nr.hearing_date:
			next_hearing_map[key] = nr.hearing_date
	return next_hearing_map


def _get_task_assignment_maps(rows):
	task_subjects = list(
		{
			subject
			for row in rows
			if (subject := _build_task_subject(row.case_id, row.hearing_date))
		}
	)
	if not task_subjects:
		return {}, {}

	task = frappe.qb.DocType("Task")
	task_rows = (
		frappe.qb.from_(task)
		.select(task.subject, task._assign)
		.where(task.subject.isin(task_subjects))
		.run(as_dict=True)
	)

	task_assign_map = {}
	user_ids = set()
	for tr in task_rows:
		if tr.subject in task_assign_map or not tr._assign:
			continue
		try:
			assignees = json.loads(tr._assign)
		except (ValueError, TypeError):
			assignees = []
		if assignees:
			first_user = assignees[0]
			task_assign_map[tr.subject] = first_user
			user_ids.add(first_user)

	user_name_map = {}
	if user_ids:
		user = frappe.qb.DocType("User")
		user_rows = (
			frappe.qb.from_(user)
			.select(user.name, user.full_name)
			.where(user.name.isin(list(user_ids)))
			.run(as_dict=True)
		)
		user_name_map = {u.name: u.full_name or u.name for u in user_rows}

	return task_assign_map, user_name_map
