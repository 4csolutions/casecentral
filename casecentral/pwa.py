# Copyright (c) 2026, 4C Solutions and contributors
# For license information, please see license.txt

import json
import os
import re
from typing import Any
from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import add_days, cint, today
from werkzeug.wrappers import Response

PROTECTED_DOC_FIELDS = frozenset({
	"name",
	"owner",
	"creation",
	"modified",
	"modified_by",
	"docstatus",
	"idx",
	"amended_from",
})

PROTECTED_CHILD_FIELDS = frozenset({
	"owner",
	"creation",
	"modified",
	"modified_by",
	"docstatus",
	"parent",
	"parentfield",
	"parenttype",
})

ALLOWED_PWA_REPORTS = frozenset({
	"Case Diary",
	"Case Central Metrics",
	"Court Matters without Case",
	"Matter Analytics",
	"Case Task List",
})


def _get_pwa_cache_version() -> str:
	"""Derives a version string from code mtimes so static asset updates auto-refresh the PWA."""
	try:
		app_html = frappe.get_app_path("casecentral", "www", "casecentral_app.html")
		pwa_py = frappe.get_app_path("casecentral", "pwa.py")
		m1 = int(os.path.getmtime(app_html)) if os.path.exists(app_html) else 0
		m2 = int(os.path.getmtime(pwa_py)) if os.path.exists(pwa_py) else 0
		return f"casecentral-pwa-{m1}-{m2}"
	except Exception:
		return "casecentral-pwa-v3"


# Only static, non-personalized assets are cached. Authenticated HTML pages
# (/casecentral-app, /pwa) embed per-session CSRF tokens and user identity and
# must never be served from a shared Service Worker cache.
SERVICE_WORKER_TEMPLATE = r"""
const CACHE_NAME = '__CACHE_VERSION__';
const STATIC_ASSET_URLS = [
  '/assets/casecentral/frontend/manifest.webmanifest',
  '/assets/casecentral/images/pwa-192x192.png',
  '/assets/casecentral/images/pwa-512x512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return Promise.allSettled(
        STATIC_ASSET_URLS.map((url) => cache.add(url).catch(() => null))
      );
    }).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never cache API calls, auth endpoints, or personalized HTML shells
  if (url.pathname.startsWith('/api/') || req.mode === 'navigate') {
    return;
  }

  // Cache-first for immutable content-hashed Vite bundles (0ms repeat loads)
  if (url.pathname.startsWith('/assets/casecentral/frontend/assets/')) {
    event.respondWith(
      caches.match(req).then((cached) => {
        if (cached) return cached;
        return fetch(req).then((res) => {
          if (res && res.status === 200) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        });
      })
    );
    return;
  }

  // Network-first for unhashed static assets (manifest, icons)
  if (url.pathname.startsWith('/assets/casecentral/')) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res && res.status === 200) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req))
    );
  }
});
""".strip()


@frappe.whitelist(allow_guest=True, methods=["GET"])
def service_worker():
	"""Serves the Case Central PWA Service Worker with auto-versioning."""
	sw_code = SERVICE_WORKER_TEMPLATE.replace("__CACHE_VERSION__", _get_pwa_cache_version())
	return Response(
		sw_code,
		mimetype="application/javascript",
		headers={
			"Service-Worker-Allowed": "/casecentral",
			"Cache-Control": "no-cache, no-store, must-revalidate",
		},
	)


MODULE_CATALOG = [
	{
		"id": "overview",
		"title": "Dashboard",
		"icon": "layout-dashboard",
		"doctypes": [],
	},
	{
		"id": "clients",
		"title": "Client Management",
		"icon": "users",
		"doctypes": [
			{"doctype": "Customer", "label": "Client", "icon": "user-check"},
			{"doctype": "Contact", "label": "Contact", "icon": "contact"},
		],
	},
	{
		"id": "matters",
		"title": "Matter Management",
		"icon": "scale",
		"doctypes": [
			{"doctype": "Matter", "label": "Matter", "icon": "briefcase"},
			{"doctype": "Task", "label": "Task", "icon": "check-square"},
			{"doctype": "Legal Service Entry", "label": "Legal Service Entry", "icon": "file-plus"},
		],
	},
	{
		"id": "cases",
		"title": "Case Management",
		"icon": "gavel",
		"doctypes": [
			{"doctype": "Case", "label": "Case", "icon": "gavel"},
			{"doctype": "Caveat", "label": "Caveat", "icon": "alert-circle"},
		],
	},
	{
		"id": "appointments",
		"title": "Appointments",
		"icon": "calendar",
		"doctypes": [
			{"doctype": "Customer Appointment", "label": "Customer Appointment", "icon": "calendar"},
			{"doctype": "Lawyer Schedule", "label": "Lawyer Schedule", "icon": "clock"},
			{"doctype": "Timesheet", "label": "Timesheet", "icon": "timer"},
		],
	},
	{
		"id": "file-movement",
		"title": "Operations",
		"icon": "folder-sync",
		"doctypes": [
			{"doctype": "File Movement", "label": "File Movement", "icon": "folder-sync"},
			{"doctype": "Document Outward", "label": "Document Outward", "icon": "send"},
		],
	},
	{
		"id": "legal-templates",
		"title": "Legal Documents",
		"icon": "file-text",
		"doctypes": [
			{"doctype": "Legal Templates", "label": "Legal Templates", "icon": "file-text"},
			{"doctype": "Legal Notice", "label": "Legal Notice", "icon": "mail"},
			{"doctype": "Postal Order", "label": "Postal Order", "icon": "package"},
		],
	},
	{
		"id": "billing",
		"title": "Legal Services & Billing",
		"icon": "receipt",
		"doctypes": [
			{"doctype": "Sales Invoice", "label": "Sales Invoice", "icon": "file-spreadsheet"},
			{"doctype": "Payment Entry", "label": "Payment Entry", "icon": "credit-card"},
		],
	},
	{
		"id": "library",
		"title": "Law Library",
		"icon": "book-open",
		"doctypes": [
			{"doctype": "Book", "label": "Book", "icon": "book"},
			{"doctype": "Lend Book", "label": "Lend Book", "icon": "book-up"},
		],
	},
	{
		"id": "quality",
		"title": "Quality Assurance",
		"icon": "shield-check",
		"doctypes": [
			{"doctype": "Quality Goal", "label": "Quality Goal", "icon": "target"},
			{"doctype": "Quality Review", "label": "Quality Review", "icon": "clipboard-check"},
		],
	},
]


def _validate_doctype(doctype: Any) -> str:
	"""Ensures doctype is a valid non-empty string referencing an existing DocType."""
	if not isinstance(doctype, str) or not doctype.strip():
		frappe.throw(_("Invalid DocType"))
	if not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType {0} not found").format(doctype))
	return doctype


def _safe_count(doctype: str, filters: dict | None = None) -> int:
	"""Permission-aware record count respecting User Permissions and if_owner."""
	if not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
		return 0
	try:
		rows = frappe.get_list(
			doctype,
			filters=filters or {},
			fields=[{"COUNT": "name", "as": "total"}],
			limit=1,
		)
		return cint(rows[0].get("total")) if rows else 0
	except Exception:
		return 0


def _sanitize_doc_payload(meta, doc_data: dict, permitted_levels: set[int]) -> dict:
	"""Filters client-supplied fields to editable fields at permitted permlevels."""
	cleaned = {}
	for key, val in doc_data.items():
		if not isinstance(key, str) or key in PROTECTED_DOC_FIELDS:
			continue
		df = meta.get_field(key)
		if not df:
			continue
		if (df.permlevel or 0) not in permitted_levels:
			continue
		if df.fieldtype == "Table":
			if not isinstance(val, list):
				continue
			child_meta = frappe.get_meta(df.options)
			sanitized_rows = []
			for row in val:
				if not isinstance(row, dict):
					continue
				clean_row = {}
				for ck, cv in row.items():
					if not isinstance(ck, str) or ck in PROTECTED_CHILD_FIELDS:
						continue
					if ck == "name" or child_meta.has_field(ck):
						clean_row[ck] = cv
				sanitized_rows.append(clean_row)
			cleaned[key] = sanitized_rows
		else:
			cleaned[key] = val
	return cleaned


@frappe.whitelist(methods=["GET", "POST"])
def get_pwa_bootstrap() -> dict:
	"""Returns permitted modules, doctypes, user info, and firm branding for the PWA."""
	from casecentral.utils import get_firm_branding

	# Single-query existence & issingle lookup for only the catalog DocTypes
	catalog_dts = [dt_info["doctype"] for mod in MODULE_CATALOG for dt_info in mod.get("doctypes", [])]
	dt_rows = frappe.get_all(
		"DocType",
		filters={"name": ["in", catalog_dts]},
		fields=["name", "issingle"],
	)
	dt_single_map = {r["name"]: bool(r["issingle"]) for r in dt_rows}

	permitted_modules = []
	for mod in MODULE_CATALOG:
		if not mod["doctypes"]:
			permitted_modules.append(mod)
			continue
		allowed_dts = []
		for dt_info in mod["doctypes"]:
			dt = dt_info["doctype"]
			if dt in dt_single_map and frappe.has_permission(dt, "read"):
				allowed_dts.append({
					**dt_info,
					"can_create": bool(frappe.has_permission(dt, "create")),
					"can_write": bool(frappe.has_permission(dt, "write")),
					"is_single": dt_single_map[dt],
				})
		if allowed_dts:
			permitted_modules.append({**mod, "doctypes": allowed_dts})

	user_doc = frappe.get_cached_doc("User", frappe.session.user)
	return {
		"user": {
			"name": frappe.session.user,
			"full_name": user_doc.full_name or frappe.session.user,
			"user_image": user_doc.user_image,
		},
		"branding": get_firm_branding(),
		"modules": permitted_modules,
		"raven_installed": "raven" in frappe.get_installed_apps(),
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_dashboard_summary() -> dict:
	"""Returns live KPIs, upcoming hearings, and recent matters/cases for the PWA dashboard."""
	today_str = today()
	next_week = add_days(today_str, 7)

	def _group_counts(dt: str, field: str, extra_filters: dict | None = None, limit: int = 8) -> list[dict]:
		if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
			return []
		if not frappe.get_meta(dt).has_field(field):
			return []
		try:
			rows = frappe.get_list(
				dt,
				filters=extra_filters or {},
				fields=[f"{field} as label", {"COUNT": "name", "as": "value"}],
				group_by=field,
				order_by="value desc",
				limit=limit,
			)
			return [{"label": r.get("label") or "Unassigned", "value": cint(r.get("value"))} for r in rows]
		except Exception:
			return []

	matter_summary_all = _group_counts("Matter", "status", limit=20)
	task_summary_all = _group_counts("Task", "status", limit=20)
	matter_status_map = {r["label"]: r["value"] for r in matter_summary_all}
	task_status_map = {r["label"]: r["value"] for r in task_summary_all}

	kpis = {
		"clients_count": _safe_count("Customer", {"disabled": 0}),
		"total_matters": sum(v for k, v in matter_status_map.items() if k != "Cancelled"),
		"active_matters": sum(matter_status_map.get(s, 0) for s in ("Open", "Working", "Pending")),
		"active_cases": _safe_count("Case", {"status": ["in", ["Pending", "InProgress"]]}),
		"open_tasks": sum(task_status_map.get(s, 0) for s in ("Open", "Working", "Pending Review")),
		"completed_tasks": task_status_map.get("Completed", 0),
		"files_out": _safe_count(
			"File Movement",
			{
				"status": ["in", ["Taken Away", "Taken Away / Incoming Created", "Incoming Created", "Missing Files"]],
				"docstatus": 1,
			},
		),
		"appointments": _safe_count("Customer Appointment", {"status": ["in", ["Scheduled", "Open", "In-Progress"]]}),
		"legal_templates": _safe_count("Legal Templates"),
	}

	charts = {
		"matter_summary": matter_summary_all[:8],
		"task_summary": task_summary_all[:8],
		"matter_by_service": _group_counts("Matter", "service", {"docstatus": 1, "status": ["!=", "Cancelled"]}),
		"case_by_courts": _group_counts("Case", "service"),
	}

	upcoming_hearings = []
	if frappe.has_permission("Case", "read"):
		upcoming_hearings = frappe.get_list(
			"Case",
			filters={"next_hearing_date": ["between", [today_str, next_week]]},
			fields=["name", "case_title", "court", "next_hearing_date", "status", "customer_name"],
			order_by="next_hearing_date asc",
			limit=8,
		)

	recent_matters = []
	if frappe.has_permission("Matter", "read"):
		recent_matters = frappe.get_list(
			"Matter",
			fields=["name", "customer_name", "matter_type", "service", "status", "modified"],
			order_by="modified desc",
			limit=6,
		)

	recent_movements = []
	if frappe.db.exists("DocType", "File Movement") and frappe.has_permission("File Movement", "read"):
		recent_movements = frappe.get_list(
			"File Movement",
			fields=["name", "giver", "receiver", "status", "movement_date", "docstatus"],
			order_by="modified desc",
			limit=6,
		)

	return {
		"kpis": kpis,
		"charts": charts,
		"upcoming_hearings": upcoming_hearings,
		"recent_matters": recent_matters,
		"recent_movements": recent_movements,
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_home_today() -> dict:
	"""Returns Today's Appointments and Today's Hearings for the Home screen."""
	today_str = today()

	todays_appointments = []
	if frappe.db.exists("DocType", "Customer Appointment") and frappe.has_permission("Customer Appointment", "read"):
		appt_meta = frappe.get_meta("Customer Appointment")
		appt_fields = [
			f
			for f in ["name", "customer", "customer_name", "employee", "appointment_date", "appointment_time", "status", "google_meet_link"]
			if f == "name" or appt_meta.has_field(f)
		]
		todays_appointments = frappe.get_list(
			"Customer Appointment",
			filters={"appointment_date": today_str, "status": ["!=", "Cancelled"]},
			fields=appt_fields,
			order_by="appointment_time asc" if appt_meta.has_field("appointment_time") else "modified desc",
			limit=25,
		)

	todays_hearings = []
	if frappe.db.exists("DocType", "Case") and frappe.has_permission("Case", "read"):
		case_meta = frappe.get_meta("Case")
		case_fields = [
			f
			for f in ["name", "case_title", "court", "case_stage", "next_hearing_date", "status", "customer_name"]
			if f == "name" or case_meta.has_field(f)
		]
		todays_hearings = frappe.get_list(
			"Case",
			filters={"next_hearing_date": today_str},
			fields=case_fields,
			order_by="modified desc",
			limit=25,
		)

	return {
		"today": today_str,
		"todays_appointments": todays_appointments,
		"todays_hearings": todays_hearings,
	}


def _build_doctype_filter_meta(doctype: str, meta) -> list[dict]:
	"""Returns end-user friendly filter definitions for any DocType list view."""
	current_year = cint(today()[:4]) or 2026
	year_options = [""] + [str(y) for y in range(current_year, current_year - 10, -1)]

	presets = {
		"Case": [
			{"fieldname": "customer_name", "label": "Client", "fieldtype": "Link", "options": "Customer"},
			{"fieldname": "case_no", "label": "Case No", "fieldtype": "Data"},
			{"fieldname": "case_year", "label": "Case Year", "fieldtype": "Select", "options": year_options},
			{"fieldname": "court", "label": "Court", "fieldtype": "Link", "options": "Court"},
			{"fieldname": "case_type", "label": "Case Type", "fieldtype": "Link", "options": "Case Type"},
			{"fieldname": "case_stage", "label": "Stage", "fieldtype": "Link", "options": "Case Stage"},
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Pending", "InProgress", "Closed", "Disposed"]},
			{"fieldname": "next_hearing_date", "label": "Hearing Date", "fieldtype": "Date"},
		],
		"Matter": [
			{"fieldname": "customer", "label": "Client", "fieldtype": "Link", "options": "Customer"},
			{"fieldname": "matter_type", "label": "Category", "fieldtype": "Link", "options": "Matter Type"},
			{"fieldname": "service", "label": "Service", "fieldtype": "Link", "options": "Service"},
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Open", "Working", "Pending", "Completed", "Cancelled"]},
		],
		"File Movement": [
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Draft", "Taken Away", "Taken Away / Incoming Created", "Missing Files", "Received", "Cancelled"]},
			{"fieldname": "giver", "label": "Given By", "fieldtype": "Link", "options": "Employee"},
			{"fieldname": "receiver", "label": "Received By", "fieldtype": "Link", "options": "Employee"},
			{"fieldname": "movement_date", "label": "Movement Date", "fieldtype": "Date"},
		],
		"Customer Appointment": [
			{"fieldname": "customer", "label": "Client", "fieldtype": "Link", "options": "Customer"},
			{"fieldname": "employee", "label": "Lawyer", "fieldtype": "Link", "options": "Employee"},
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Open", "Scheduled", "Closed", "Cancelled", "Expired"]},
			{"fieldname": "appointment_date", "label": "Date", "fieldtype": "Date"},
		],
		"Task": [
			{"fieldname": "matter", "label": "Matter", "fieldtype": "Link", "options": "Matter"},
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Open", "Working", "Pending Review", "Completed", "Cancelled"]},
			{"fieldname": "priority", "label": "Priority", "fieldtype": "Select", "options": ["", "Low", "Medium", "High", "Urgent"]},
		],
		"Legal Service Entry": [
			{"fieldname": "matter", "label": "Matter", "fieldtype": "Link", "options": "Matter"},
			{"fieldname": "invoiced", "label": "Billing Status", "fieldtype": "Select", "options": [{"value": "", "label": "All"}, {"value": "0", "label": "Unbilled"}, {"value": "1", "label": "Invoiced"}]},
		],
		"Sales Invoice": [
			{"fieldname": "customer", "label": "Client", "fieldtype": "Link", "options": "Customer"},
			{"fieldname": "matter", "label": "Matter", "fieldtype": "Link", "options": "Matter"},
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Draft", "Unpaid", "Paid", "Overdue", "Cancelled"]},
		],
		"Payment Entry": [
			{"fieldname": "party", "label": "Client", "fieldtype": "Link", "options": "Customer"},
			{"fieldname": "custom_matter", "label": "Matter", "fieldtype": "Link", "options": "Matter"},
		],
		"Legal Templates": [
			{"fieldname": "_tpl_status", "label": "Template Status", "fieldtype": "Select", "options": [{"value": "", "label": "All"}, {"value": "ready_dt", "label": "DocType Created"}, {"value": "has_file", "label": "Template Uploaded"}, {"value": "draft", "label": "Needs File"}]},
		],
		"Caveat": [
			{"fieldname": "matter", "label": "Matter", "fieldtype": "Link", "options": "Matter"},
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Active", "Expired"]},
		],
		"Book": [
			{"fieldname": "book_type", "label": "Category", "fieldtype": "Link", "options": "Book Type"},
			{"fieldname": "status", "label": "Availability", "fieldtype": "Select", "options": ["", "Available", "Issued"]},
		],
		"Lend Book": [
			{"fieldname": "book_id", "label": "Book", "fieldtype": "Link", "options": "Book"},
			{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Issued", "Returned"]},
		],
	}

	if doctype in presets:
		out = []
		for f in presets[doctype]:
			fn = f["fieldname"]
			if fn.startswith("_") or meta.has_field(fn) or fn == "name":
				out.append(dict(f))
		if doctype == "Case" and meta.has_field("customer"):
			for item in out:
				if item["fieldname"] == "customer_name":
					item["fieldname"] = "customer"
		return out

	# Generic fallback: expose up to 4 standard filter fields from DocType meta
	auto_filters = []
	for df in meta.fields:
		if df.in_standard_filter and df.fieldtype in ("Select", "Link", "Date", "Int", "Data"):
			fitem = {"fieldname": df.fieldname, "label": df.label or df.fieldname, "fieldtype": df.fieldtype}
			if df.fieldtype == "Select":
				fitem["options"] = [""] + [o for o in str(df.options or "").split("\n") if o]
			elif df.fieldtype == "Link" and df.options:
				fitem["options"] = df.options
			auto_filters.append(fitem)
			if len(auto_filters) >= 4:
				break
	return auto_filters


@frappe.whitelist(methods=["GET", "POST"])
def get_doctype_records(
	doctype: str,
	search: str | None = None,
	filters: str | dict | None = None,
	limit: int = 40,
	offset: int = 0,
) -> dict:
	"""Lists records for any permitted Case Central DocType with search, smart filters, and list-view columns."""
	doctype = _validate_doctype(doctype)
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted to read {0}").format(doctype), frappe.PermissionError)

	meta = frappe.get_meta(doctype)
	if meta.issingle:
		doc = frappe.get_doc(doctype)
		doc.check_permission("read")
		return {
			"is_single": True,
			"doc": doc.as_dict(),
			"columns": [],
			"records": [],
			"filter_meta": [],
		}

	raw_filters = {}
	if filters:
		parsed_raw = json.loads(filters) if isinstance(filters, str) else filters
		if isinstance(parsed_raw, dict):
			raw_filters = parsed_raw

	parsed_filters = {}
	for k, v in raw_filters.items():
		if not isinstance(k, str) or v in (None, ""):
			continue
		# Prevent ORM filter operator injection via list/dict payloads
		if not isinstance(v, (str, int, float)):
			continue
		if doctype == "Legal Templates" and k == "_tpl_status":
			if v == "ready_dt":
				parsed_filters["related_doctype"] = ["is", "set"]
			elif v == "has_file":
				parsed_filters["related_doctype"] = ["is", "not set"]
				parsed_filters["template_file"] = ["is", "set"]
			elif v == "draft":
				parsed_filters["template_file"] = ["is", "not set"]
			continue
		if not meta.has_field(k) and k != "name":
			continue
		df = meta.get_field(k)
		if df and df.fieldtype == "Datetime":
			parsed_filters[k] = ["between", [f"{v} 00:00:00", f"{v} 23:59:59"]]
		elif df and df.fieldtype == "Data":
			parsed_filters[k] = ["like", f"%{str(v).strip()}%"]
		elif df and df.fieldtype in ("Int", "Check"):
			parsed_filters[k] = cint(v)
		else:
			parsed_filters[k] = v

	list_fields = ["name", "modified", "docstatus"]
	columns = []
	if meta.title_field and meta.title_field not in list_fields:
		list_fields.append(meta.title_field)
		df = meta.get_field(meta.title_field)
		if df:
			columns.append({"fieldname": df.fieldname, "label": df.label, "fieldtype": df.fieldtype})

	for df in meta.fields:
		if df.in_list_view and df.fieldtype not in ("Table", "Table MultiSelect", "HTML", "Section Break", "Column Break", "Tab Break"):
			if df.fieldname not in list_fields:
				list_fields.append(df.fieldname)
			if len(columns) < 5:
				columns.append({"fieldname": df.fieldname, "label": df.label, "fieldtype": df.fieldtype})

	if not any(c["fieldname"] == "status" for c in columns) and meta.has_field("status"):
		if "status" not in list_fields:
			list_fields.append("status")
		columns.append({"fieldname": "status", "label": "Status", "fieldtype": "Data"})

	extra_list_fields = {
		"File Movement": ["has_incoming", "status"],
		"Legal Templates": ["related_doctype", "template_file"],
		"Legal Service Entry": ["invoiced"],
		"Customer Appointment": ["status", "appointment_date"],
	}
	for ef in extra_list_fields.get(doctype, []):
		if ef not in list_fields and meta.has_field(ef):
			list_fields.append(ef)

	or_filters = None
	if isinstance(search, str) and search.strip():
		term = f"%{search.strip()}%"
		or_filters = [["name", "like", term]]
		for df in meta.fields:
			if df.fieldtype in ("Data", "Link", "Select", "Small Text") and (
				df.in_list_view or df.in_standard_filter or df.fieldname == meta.title_field
			):
				or_filters.append([df.fieldname, "like", term])
				if len(or_filters) >= 6:
					break

	records = frappe.get_list(
		doctype,
		filters=parsed_filters,
		or_filters=or_filters,
		fields=list_fields[:10],
		order_by="modified desc",
		limit_start=max(cint(offset), 0),
		limit=max(1, min(cint(limit) or 40, 100)),
	)

	return {
		"is_single": False,
		"is_submittable": bool(meta.is_submittable),
		"title_field": meta.title_field or "name",
		"columns": columns,
		"records": records,
		"filter_meta": _build_doctype_filter_meta(doctype, meta),
		"can_create": bool(frappe.has_permission(doctype, "create")),
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_doctype_meta_and_doc(doctype: str, name: str | None = None) -> dict:
	"""Returns editable field schema and optional document data for the PWA form drawer."""
	doctype = _validate_doctype(doctype)
	if name is not None and not isinstance(name, str):
		frappe.throw(_("Invalid document name"))

	ptype = "read" if name else "create"
	if not frappe.has_permission(doctype, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	meta = frappe.get_meta(doctype)
	fields = []
	supported_types = {
		"Data", "Link", "Dynamic Link", "Select", "Date", "Datetime", "Time", "Int", "Float",
		"Currency", "Percent", "Check", "Small Text", "Text", "Long Text",
		"Text Editor", "Phone", "Read Only", "Attach", "Attach Image", "Barcode",
		"Color", "Rating", "Table", "Section Break", "Column Break", "Tab Break",
	}

	for df in meta.fields:
		if df.hidden or df.fieldtype not in supported_types:
			continue
		fields.append({
			"fieldname": df.fieldname,
			"label": df.label or df.fieldname,
			"fieldtype": df.fieldtype,
			"options": df.options,
			"reqd": bool(df.reqd),
			"read_only": bool(df.read_only),
			"allow_on_submit": bool(df.allow_on_submit),
			"depends_on": df.depends_on or "",
			"read_only_depends_on": df.read_only_depends_on or "",
			"fetch_from": df.fetch_from or "",
			"default": df.default,
		})

	doc_dict = None
	linked_templates = []
	child_tables = []
	has_connections = False
	if name:
		doc = frappe.get_doc(doctype, name)
		doc.check_permission("read")
		doc_dict = doc.as_dict()
		if frappe.db.exists("DocType", "Legal Templates") and frappe.has_permission("Legal Templates", "read"):
			linked_templates = frappe.get_list(
				"Legal Templates",
				filters={"related_doctype": doctype},
				fields=["name", "template_name", "template_file"],
			)
		has_connections = bool(meta.links)
	elif meta.issingle:
		doc = frappe.get_doc(doctype)
		doc.check_permission("read")
		doc_dict = doc.as_dict()

	current_section_dep = ""
	for df in meta.fields:
		if df.fieldtype in ("Section Break", "Tab Break"):
			current_section_dep = df.depends_on or ""
			continue
		if df.fieldtype == "Table" and not df.hidden:
			rows = (doc_dict.get(df.fieldname) or []) if doc_dict else []
			child_meta = frappe.get_meta(df.options)
			child_cols = [
				{
					"fieldname": cdf.fieldname,
					"label": cdf.label or cdf.fieldname,
					"fieldtype": cdf.fieldtype,
					"options": cdf.options,
				}
				for cdf in child_meta.fields
				if cdf.in_list_view and cdf.fieldtype not in ("Section Break", "Column Break", "Tab Break")
			][:5]
			if not child_cols:
				child_cols = [
					{
						"fieldname": cdf.fieldname,
						"label": cdf.label or cdf.fieldname,
						"fieldtype": cdf.fieldtype,
						"options": cdf.options,
					}
					for cdf in child_meta.fields
					if cdf.fieldtype not in ("Section Break", "Column Break", "Tab Break")
				][:4]
			all_child_fields = [
				{
					"fieldname": cdf.fieldname,
					"label": cdf.label or cdf.fieldname,
					"fieldtype": cdf.fieldtype,
					"options": cdf.options,
					"reqd": bool(cdf.reqd),
					"read_only": bool(cdf.read_only),
				}
				for cdf in child_meta.fields
				if not cdf.hidden and cdf.fieldtype not in ("Section Break", "Column Break", "Tab Break", "HTML")
			]
			eff_dep = df.depends_on or current_section_dep
			child_tables.append({
				"fieldname": df.fieldname,
				"label": df.label or df.fieldname,
				"options": df.options,
				"depends_on": eff_dep,
				"allow_on_submit": bool(df.allow_on_submit),
				"read_only": bool(df.read_only),
				"read_only_depends_on": df.read_only_depends_on or "",
				"columns": child_cols,
				"all_fields": all_child_fields,
				"rows": rows,
			})

	return {
		"doctype": doctype,
		"is_single": bool(meta.issingle),
		"is_submittable": bool(meta.is_submittable),
		"title_field": meta.title_field or "name",
		"fields": fields,
		"doc": doc_dict,
		"child_tables": child_tables,
		"has_connections": has_connections,
		"linked_templates": linked_templates,
		"can_write": bool(frappe.has_permission(doctype, "write")),
		"can_submit": bool(meta.is_submittable and frappe.has_permission(doctype, "submit")),
		"can_cancel": bool(meta.is_submittable and frappe.has_permission(doctype, "cancel")),
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_doc_connections(doctype: str, name: str) -> list[dict]:
	"""Lazily fetches grouped connected records for a document when the Connections sheet is opened."""
	doctype = _validate_doctype(doctype)
	if not isinstance(name, str) or not name.strip():
		return []
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")

	meta = frappe.get_meta(doctype)
	connected = []
	seen_links = set()
	for lk in (meta.links or []):
		lt = lk.link_doctype
		lf = lk.link_fieldname
		if not lt or not lf or (lt, lf) in seen_links:
			continue
		seen_links.add((lt, lf))
		if not frappe.db.exists("DocType", lt) or not frappe.has_permission(lt, "read"):
			continue
		try:
			linked_rows = frappe.get_list(
				lt,
				filters={lf: name},
				fields=["name"],
				limit=8,
				order_by="modified desc",
			)
			total = len(linked_rows) if len(linked_rows) < 8 else _safe_count(lt, {lf: name})
			connected.append({
				"doctype": lt,
				"fieldname": lf,
				"group": lk.group or "Connections",
				"items": [r.name for r in linked_rows],
				"count": total,
				"can_create": bool(frappe.has_permission(lt, "create")),
			})
		except Exception:
			pass
	return connected


@frappe.whitelist(methods=["POST"])
def save_pwa_doc(doctype: str, doc_data: str | dict) -> dict:
	"""Creates or updates a document from the PWA form drawer with permlevel & permission enforcement."""
	doctype = _validate_doctype(doctype)
	if isinstance(doc_data, str):
		doc_data = json.loads(doc_data)
	if not isinstance(doc_data, dict):
		frappe.throw(_("Invalid document payload"))

	meta = frappe.get_meta(doctype)
	name = doc_data.get("name")
	if name is not None and not isinstance(name, str):
		frappe.throw(_("Invalid document name"))

	if meta.issingle:
		if not frappe.has_permission(doctype, "write"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		doc = frappe.get_doc(doctype)
		permitted_levels = set(doc.get_permlevel_access("write"))
		doc.update(_sanitize_doc_payload(meta, doc_data, permitted_levels))
		doc.save()
	elif name and frappe.db.exists(doctype, name):
		doc = frappe.get_doc(doctype, name)
		doc.check_permission("write")
		permitted_levels = set(doc.get_permlevel_access("write"))
		doc.update(_sanitize_doc_payload(meta, doc_data, permitted_levels))
		doc.save()
	else:
		if not frappe.has_permission(doctype, "create"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		doc = frappe.new_doc(doctype)
		permitted_levels = set(doc.get_permlevel_access("write")) or {0}
		doc.update(_sanitize_doc_payload(meta, doc_data, permitted_levels))
		doc.insert()

	# Keep Book & Lend Book status synchronized atomically within the same transaction
	if doctype == "Lend Book" and doc.get("book_id"):
		returned = bool(doc.get("return_date"))
		if frappe.has_permission("Book", "write"):
			frappe.db.set_value("Book", doc.book_id, "status", "Available" if returned else "Issued")
		doc.db_set("status", "Returned" if returned else "Issued", update_modified=False)

	return {"status": "success", "name": doc.name, "doc": doc.as_dict()}


@frappe.whitelist(methods=["POST"])
def submit_or_cancel_pwa_doc(doctype: str, name: str, action: str) -> dict:
	"""Submits or cancels a submittable document from the PWA."""
	doctype = _validate_doctype(doctype)
	if not isinstance(name, str) or not name.strip():
		frappe.throw(_("Invalid document name"))
	if action not in ("submit", "cancel"):
		frappe.throw(_("Invalid action"))

	doc = frappe.get_doc(doctype, name)
	if action == "submit":
		doc.check_permission("submit")
		doc.submit()
	else:
		doc.check_permission("cancel")
		doc.cancel()

	return {"status": "success", "doc": doc.as_dict()}


@frappe.whitelist(methods=["GET", "POST"])
def search_link_options(doctype: str, txt: str = "", filters: str | dict | None = None) -> list[dict]:
	"""Returns quick Link field suggestions for mobile/desktop PWA form inputs."""
	if not isinstance(doctype, str) or not doctype or not frappe.db.exists("DocType", doctype):
		return []
	if not frappe.has_permission(doctype, "read"):
		return []

	meta = frappe.get_meta(doctype)
	parsed_filters = {}
	if filters:
		raw = json.loads(filters) if isinstance(filters, str) else filters
		if isinstance(raw, dict):
			for k, v in raw.items():
				if not isinstance(k, str) or (k != "name" and not meta.has_field(k)):
					continue
				if isinstance(v, (str, int, float)):
					parsed_filters[k] = v
				elif isinstance(v, list) and len(v) == 2 and v[0] in ("=", "!=") and isinstance(v[1], (str, int, float)):
					parsed_filters[k] = v

	fields = ["name"]
	if meta.title_field and meta.title_field != "name":
		fields.append(meta.title_field)

	or_filters = None
	if isinstance(txt, str) and txt.strip():
		term = f"%{txt.strip()}%"
		or_filters = [["name", "like", term]]
		if meta.title_field and meta.title_field != "name":
			or_filters.append([meta.title_field, "like", term])

	rows = frappe.get_list(
		doctype,
		filters=parsed_filters or None,
		or_filters=or_filters,
		fields=fields,
		limit=20,
		order_by="modified desc",
	)
	return [
		{
			"value": r.get("name"),
			"label": r.get(meta.title_field)
			if (meta.title_field and r.get(meta.title_field) and r.get(meta.title_field) != r.get("name"))
			else r.get("name"),
		}
		for r in rows
	]


@frappe.whitelist(methods=["POST"])
def file_movement_pwa_action(name: str, action: str, items: str | None = None):
	"""Executes File Movement lifecycle actions (create_incoming, cancel_incoming, scan) from PWA."""
	if not isinstance(action, str):
		frappe.throw(_("Invalid File Movement action"))

	from casecentral.case_central.doctype.file_movement import file_movement as fm_mod

	if action == "scan":
		if not frappe.has_permission("File Movement", "read"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		return fm_mod.get_scan_information(items if isinstance(items, str) else "")

	if not isinstance(name, str) or not name.strip():
		frappe.throw(_("Invalid File Movement name"))

	doc = frappe.get_doc("File Movement", name)
	doc.check_permission("write")

	if action == "create_incoming":
		return fm_mod.create_incoming(name)
	elif action == "cancel_incoming":
		return fm_mod.cancel_incoming(name)
	else:
		frappe.throw(_("Invalid File Movement action"))


@frappe.whitelist(methods=["GET", "POST"])
def get_pwa_calendar_events(doctype: str, start: str, end: str) -> list:
	"""Returns calendar events for Case or Customer Appointment sorted ascending by date."""
	if doctype == "Case":
		if not frappe.has_permission("Case", "read"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		from casecentral.case_central.doctype.case.case import get_events
		events = get_events(start, end) or []
		return sorted(events, key=lambda ev: str(ev.get("next_hearing_date") or ev.get("start") or ""))
	elif doctype == "Customer Appointment":
		if not frappe.has_permission("Customer Appointment", "read"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		from casecentral.case_central.doctype.customer_appointment.customer_appointment import get_events
		events = get_events(start, end) or []
		return sorted(events, key=lambda ev: str(ev.get("appointment_datetime") or ev.get("start") or ""))
	return []


@frappe.whitelist(methods=["GET", "POST"])
def get_matter_billing_info(matter: str) -> dict:
	"""Returns Matter billing summary (total billing, unpaid, advances) matching Desk."""
	if not isinstance(matter, str) or not matter.strip():
		frappe.throw(_("Invalid Matter"))
	doc = frappe.get_doc("Matter", matter)
	doc.check_permission("read")
	return doc.get_billing_info()


@frappe.whitelist(methods=["GET", "POST"])
def get_uninvoced_services_for_invoice(matter: str, company: str | None = None) -> list:
	"""Returns uninvoiced Legal Service Entries for a Matter matching Sales Invoice Desk dialog."""
	if not isinstance(matter, str) or not matter.strip():
		frappe.throw(_("Invalid Matter"))
	if not frappe.has_permission("Sales Invoice", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	matter_doc = frappe.get_doc("Matter", matter)
	matter_doc.check_permission("read")
	from casecentral.utils import get_uninvoced_legal_services
	if not company:
		company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company")
	return get_uninvoced_legal_services(matter, company)


@frappe.whitelist(methods=["POST"])
def add_legal_services_to_invoice(
	invoice_name: str | None = None,
	matter: str | None = None,
	checked_values: str | list | None = None,
) -> dict:
	"""Appends selected Legal Service Entries onto a draft Sales Invoice via set_legal_services."""
	parsed = json.loads(checked_values) if isinstance(checked_values, str) else (checked_values or [])
	if not isinstance(parsed, list) or not parsed:
		frappe.throw(_("No legal services selected"))

	if invoice_name:
		if not isinstance(invoice_name, str):
			frappe.throw(_("Invalid Sales Invoice name"))
		doc = frappe.get_doc("Sales Invoice", invoice_name)
		doc.check_permission("write")
		if doc.docstatus != 0:
			frappe.throw(_("Cannot modify a submitted or cancelled Sales Invoice"))
	else:
		if not frappe.has_permission("Sales Invoice", "create"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		doc = frappe.new_doc("Sales Invoice")
		if matter:
			matter_doc = frappe.get_doc("Matter", matter)
			matter_doc.check_permission("read")
			doc.matter = matter_doc.name
			doc.customer = matter_doc.customer

	if matter and not doc.get("matter"):
		matter_doc = frappe.get_doc("Matter", matter)
		matter_doc.check_permission("read")
		doc.matter = matter_doc.name

	# Map get_uninvoced_legal_services keys to CustomSalesInvoice.set_legal_services schema
	mapped = []
	for row in parsed:
		if not isinstance(row, dict):
			continue
		item_code = row.get("item") or row.get("service")
		if not item_code:
			continue
		mapped.append({
			"item": item_code,
			"dt": row.get("dt") or row.get("reference_type") or "Legal Service Entry",
			"dn": row.get("dn") or row.get("reference_name") or "",
			"qty": row.get("qty") or 1,
			"rate": row.get("rate") or 0,
			"income_account": row.get("income_account") or "",
			"description": row.get("description") or "",
		})

	if not mapped:
		frappe.throw(_("No valid legal services selected"))

	doc.set_legal_services(mapped)
	doc.save()
	return {"name": doc.name}


@frappe.whitelist(methods=["GET", "POST"])
def get_case_stages_for_service(service: str | None = None, txt: str = "") -> list[dict]:
	"""Returns Case Stages allowed for a Service matching Case Desk set_query."""
	if not frappe.has_permission("Case Stage", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from casecentral.case_central.doctype.case.case import get_case_stage
	safe_txt = txt if isinstance(txt, str) else ""
	rows = get_case_stage("Case Stage", safe_txt, "name", 0, 30, {"service": service} if service else {})
	return [{"value": r[0], "label": r[0]} for r in (rows or [])]


def _check_report_permission(report_name: str):
	"""Verifies the current user is permitted to read the given Report and its reference DocType."""
	if report_name not in ALLOWED_PWA_REPORTS:
		frappe.throw(_("Report {0} is not supported in PWA").format(report_name))
	if not frappe.db.exists("Report", report_name):
		frappe.throw(_("Report {0} not found").format(report_name))
	report_doc = frappe.get_doc("Report", report_name)
	if not report_doc.is_permitted():
		frappe.throw(_("Not permitted to access report {0}").format(report_name), frappe.PermissionError)
	if report_doc.ref_doctype and not frappe.has_permission(report_doc.ref_doctype, "read"):
		frappe.throw(_("Not permitted to read {0}").format(report_doc.ref_doctype), frappe.PermissionError)


@frappe.whitelist(methods=["GET", "POST"])
def get_pwa_report_meta(report_name: str) -> dict:
	"""Returns filter metadata and default filter values for Case Central reports."""
	_check_report_permission(report_name)
	today_str = today()
	default_company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company") or ""
	if report_name == "Case Diary":
		return {
			"filters": [
				{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date", "default": today_str, "reqd": 1},
				{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date", "default": today_str, "reqd": 1},
				{"fieldname": "service", "label": "Service", "fieldtype": "Link", "options": "Service", "filters": {"service_type": "Cases"}},
				{"fieldname": "case_stage", "label": "Case Stage", "fieldtype": "Link", "options": "Case Stage"},
			]
		}
	elif report_name == "Case Central Metrics":
		years = []
		try:
			from casecentral.case_central.report.case_central_metrics.case_central_metrics import get_applicable_calendar_years
			years = get_applicable_calendar_years() or []
		except Exception:
			years = []
		curr_year = str(years[-1]) if years else today_str[:4]
		fy_names = []
		default_fy = ""
		try:
			fys = frappe.get_list(
				"Fiscal Year",
				filters={"disabled": 0},
				fields=["name", "year_start_date"],
				order_by="year_start_date desc",
				limit=10,
			)
			fy_names = [f["name"] for f in fys if f.get("name")]
			non_test = [f["name"] for f in fys if f.get("name") and not str(f["name"]).startswith("_Test")]
			default_fy = non_test[0] if non_test else (fy_names[0] if fy_names else "")
		except Exception:
			pass
		return {
			"filters": [
				{"fieldname": "company", "label": "Company", "fieldtype": "Link", "options": "Company", "default": default_company, "reqd": 1},
				{"fieldname": "report", "label": "Report Type", "fieldtype": "Select", "options": ["Task", "Matter", "Case"], "default": "Task", "reqd": 1},
				{"fieldname": "filter_based_on", "label": "Filter Based On", "fieldtype": "Select", "options": ["Fiscal Year", "Calendar Year", "Date Range"], "default": "Fiscal Year" if default_fy else "Calendar Year", "reqd": 1},
				{"fieldname": "periodicity", "label": "Periodicity", "fieldtype": "Select", "options": ["Monthly", "Quarterly", "Half-Yearly", "Yearly"], "default": "Monthly", "reqd": 1},
				{"fieldname": "from_fiscal_year", "label": "From Fiscal Year", "fieldtype": "Select", "options": fy_names or [default_fy], "default": default_fy},
				{"fieldname": "to_fiscal_year", "label": "To Fiscal Year", "fieldtype": "Select", "options": fy_names or [default_fy], "default": default_fy},
				{"fieldname": "from_year", "label": "From Year", "fieldtype": "Select", "options": years or [curr_year], "default": curr_year},
				{"fieldname": "to_year", "label": "To Year", "fieldtype": "Select", "options": years or [curr_year], "default": curr_year},
			]
		}
	elif report_name == "Court Matters without Case":
		return {
			"filters": [
				{"fieldname": "service", "label": "Service", "fieldtype": "Link", "options": "Service"},
				{"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": ["", "Open", "Working", "Pending", "Completed", "Cancelled"]},
			]
		}
	elif report_name == "Matter Analytics":
		return {
			"filters": [
				{"fieldname": "matter_type", "label": "Matter Type", "fieldtype": "Link", "options": "Matter Type"},
				{"fieldname": "service_type", "label": "Service Type", "fieldtype": "Link", "options": "Service Type"},
				{"fieldname": "service", "label": "Service", "fieldtype": "Link", "options": "Service"},
				{"fieldname": "customer", "label": "Client", "fieldtype": "Link", "options": "Customer"},
				{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date"},
				{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date"},
			]
		}
	return {"filters": []}


@frappe.whitelist(methods=["GET", "POST"])
def run_pwa_report(report_name: str, filters: str | dict | None = None) -> dict:
	"""Runs any permitted Case Central Query/Script Report inside the PWA."""
	_check_report_permission(report_name)

	from frappe.desk.query_report import run as run_report
	from frappe.utils.safe_exec import ServerScriptNotEnabled

	parsed_filters = json.loads(filters) if isinstance(filters, str) else (dict(filters) if isinstance(filters, dict) else {})
	meta_info = get_pwa_report_meta(report_name)
	for fdef in meta_info.get("filters", []):
		fn = fdef["fieldname"]
		if (fn not in parsed_filters or parsed_filters.get(fn) in (None, "")) and fdef.get("default") not in (None, ""):
			parsed_filters[fn] = fdef["default"]
		# Case Diary expects list for MultiSelectList fields if provided as string
		if report_name in ("Case Diary", "Court Matters without Case") and fn in ("service", "case_stage", "status"):
			val = parsed_filters.get(fn)
			if isinstance(val, str):
				parsed_filters[fn] = [x.strip() for x in val.split(",") if x.strip()] if val.strip() else []

	try:
		res = run_report(report_name, filters=parsed_filters)
		return {
			"columns": res.get("columns") or [],
			"result": res.get("result") or [],
		}
	except ServerScriptNotEnabled:
		# Permissions were already verified via _check_report_permission above
		slug_map = {
			"Case Diary": "casecentral.case_central.report.case_diary.case_diary",
			"Case Central Metrics": "casecentral.case_central.report.case_central_metrics.case_central_metrics",
			"Court Matters without Case": "casecentral.case_central.report.court_matters_without_case.court_matters_without_case",
			"Matter Analytics": "casecentral.case_central.report.matter_analytics.matter_analytics",
		}
		mod_path = slug_map.get(report_name)
		if not mod_path:
			frappe.throw(_("Unable to execute report {0}").format(report_name))
		mod = frappe.get_module(mod_path)
		out = mod.execute(frappe._dict(parsed_filters))
		cols = out[0] if isinstance(out, (list, tuple)) and len(out) > 0 else []
		rows = out[1] if isinstance(out, (list, tuple)) and len(out) > 1 else []
		return {
			"columns": cols or [],
			"result": rows or [],
		}


@frappe.whitelist(methods=["GET", "POST"])
def get_generate_docx_options() -> dict:
	"""Returns Legal Templates with template files and selectable DocTypes for generating .docx documents."""
	if not frappe.db.exists("DocType", "Legal Templates") or not frappe.has_permission("Legal Templates", "read"):
		return {"templates": [], "doctypes": []}

	templates = frappe.get_list(
		"Legal Templates",
		filters={"template_file": ["is", "set"]},
		fields=["name", "template_name", "related_doctype", "template_file"],
		order_by="modified desc",
		limit=100,
	)

	candidate_doctypes = []
	for t in templates:
		if t.get("related_doctype") and t["related_doctype"] not in candidate_doctypes:
			candidate_doctypes.append(t["related_doctype"])

	for core_dt in ["Case", "Matter", "Customer", "Legal Notice", "Task", "Customer Appointment", "File Movement", "Sales Invoice"]:
		if core_dt not in candidate_doctypes:
			candidate_doctypes.append(core_dt)

	permitted_doctypes = [
		dt for dt in candidate_doctypes
		if frappe.db.exists("DocType", dt) and frappe.has_permission(dt, "read")
	]

	return {
		"templates": templates,
		"doctypes": permitted_doctypes,
	}


@frappe.whitelist(methods=["GET", "POST"])
def search_pwa_everything(query: str = "") -> list[dict]:
	"""Searches across permitted Case Central DocTypes by ID, title, case number, matter ID, or client name."""
	if not isinstance(query, str):
		return []
	q = query.strip()
	if len(q) < 2:
		return []

	term = f"%{q}%"
	search_specs = [
		("Matter", ["name", "customer_name", "matter_type", "service", "status"], ["name", "customer_name", "matter_type"]),
		("Case", ["name", "case_title", "case_no", "registration_number", "matter", "status"], ["name", "case_title", "case_no", "registration_number", "matter"]),
		("Customer", ["name", "customer_name", "customer_group"], ["name", "customer_name"]),
		("Task", ["name", "subject", "matter", "status"], ["name", "subject", "matter"]),
		("File Movement", ["name", "giver", "receiver", "status"], ["name", "giver", "receiver"]),
		("Customer Appointment", ["name", "customer", "employee", "status"], ["name", "customer"]),
		("Legal Templates", ["name", "template_name", "related_doctype"], ["name", "template_name"]),
		("Legal Notice", ["name", "matter", "status"], ["name", "matter"]),
		("Caveat", ["name", "caveat_title", "matter", "status"], ["name", "caveat_title", "matter"]),
		("Sales Invoice", ["name", "customer_name", "status"], ["name", "customer_name"]),
		("Book", ["name", "book_name", "author", "status"], ["name", "book_name", "author"]),
	]

	results = []
	for dt, fields, search_cols in search_specs:
		if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
			continue
		meta = frappe.get_meta(dt)
		valid_fields = [f for f in fields if f == "name" or meta.has_field(f)]
		valid_or = [[c, "like", term] for c in search_cols if c == "name" or meta.has_field(c)]
		if not valid_or:
			continue
		try:
			rows = frappe.get_list(
				dt,
				or_filters=valid_or,
				fields=valid_fields,
				order_by="modified desc",
				limit=4,
			)
			for r in rows:
				title_col = meta.title_field if (meta.title_field and r.get(meta.title_field)) else (valid_fields[1] if len(valid_fields) > 1 else "name")
				title_val = r.get(title_col) or r.get("name")
				sub_parts = [dt, r.get("name")]
				if r.get("status"):
					sub_parts.append(r.get("status"))
				results.append({
					"doctype": dt,
					"name": r.get("name"),
					"title": str(title_val),
					"subtitle": " · ".join(str(p) for p in sub_parts if p and str(p) != str(title_val)),
				})
		except Exception:
			continue

	return results[:20]


PWA_LINK_DOCTYPES = frozenset(
	dt["doctype"] for mod in MODULE_CATALOG for dt in mod.get("doctypes", [])
)

_RAVEN_IMAGE_EXTS = frozenset({"jpg", "jpeg", "png", "gif", "webp"})
_MOBILE_UA_RE = re.compile(r"android|iphone|ipad|ipod|mobile|iemobile|opera mini", re.I)


def _is_mobile_request() -> bool:
	"""Returns True when the current HTTP request comes from a mobile browser/device."""
	req = getattr(frappe.local, "request", None)
	if not req:
		return True
	ua = (req.headers.get("User-Agent") or "") if getattr(req, "headers", None) else ""
	return bool(_MOBILE_UA_RE.search(ua))


def get_raven_document_link(doctype: str, docname: str | int) -> str | None:
	"""Hook for raven_document_link_override: routes mobile clicks to /casecentral PWA and desktop to Desk."""
	if doctype not in PWA_LINK_DOCTYPES:
		return None
	if not _is_mobile_request():
		return None
	return f"/casecentral/doctype/{quote(str(doctype), safe='')}/{quote(str(docname), safe='/')}"


@frappe.whitelist(methods=["GET", "POST"])
def get_raven_channels() -> list[dict]:
	"""Returns active Raven channels and DMs for the Send a Raven dialog in PWA."""
	if "raven" not in frappe.get_installed_apps():
		return []
	from raven.api.raven_channel import get_channels

	channels = get_channels(hide_archived=True) or []
	return [
		{
			"name": ch.get("name"),
			"label": (ch.get("full_name") or ch.get("peer_user_id"))
			if ch.get("is_direct_message")
			else ch.get("channel_name"),
			"description": _("Direct Message") if ch.get("is_direct_message") else (ch.get("workspace") or ""),
			"is_direct_message": bool(ch.get("is_direct_message")),
		}
		for ch in channels
		if ch.get("name")
	]


@frappe.whitelist(methods=["GET", "POST"])
def get_doc_attachments(doctype: str, name: str) -> list[dict]:
	"""Returns files attached to a document for optional inclusion in Send a Raven."""
	doctype = _validate_doctype(doctype)
	if not isinstance(name, str) or not name.strip():
		return []
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	return frappe.get_list(
		"File",
		filters={"attached_to_doctype": doctype, "attached_to_name": name},
		fields=["name", "file_name", "file_url"],
		order_by="creation desc",
		limit=20,
	)


@frappe.whitelist(methods=["POST"])
def send_raven_from_pwa(
	doctype: str,
	name: str,
	channel_id: str,
	message: str = "",
	file_url: str = "",
) -> dict:
	"""Sends a Raven message linked to a document, matching Desk's Send a Raven button."""
	if "raven" not in frappe.get_installed_apps():
		frappe.throw(_("Raven app is not installed"))

	doctype = _validate_doctype(doctype)
	if not isinstance(name, str) or not name.strip():
		frappe.throw(_("Invalid document name"))
	if not isinstance(channel_id, str) or not channel_id.strip():
		frappe.throw(_("Please select a channel or person"))

	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")

	text = message.strip() if isinstance(message, str) else ""
	clean_file = file_url.strip() if isinstance(file_url, str) else ""

	msg_type = "Text"
	if clean_file:
		ext = clean_file.rsplit(".", 1)[-1].lower() if "." in clean_file else ""
		msg_type = "Image" if ext in _RAVEN_IMAGE_EXTS else "File"

	raven_doc = frappe.new_doc("Raven Message")
	raven_doc.channel_id = channel_id
	raven_doc.text = text
	raven_doc.json = {
		"type": "doc",
		"content": [{"type": "paragraph", "content": [{"type": "text", "text": text}] if text else []}],
	}
	raven_doc.message_type = msg_type
	if clean_file:
		raven_doc.file = clean_file
	raven_doc.link_doctype = doctype
	raven_doc.link_document = name
	raven_doc.insert()

	return {"status": "success", "name": raven_doc.name}
