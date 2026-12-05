# Copyright (c) 2026, 4C Solutions and contributors
# For license information, please see license.txt

import json
import os
import frappe
from frappe import _
from frappe.utils import today, add_days
from werkzeug.wrappers import Response


def _get_pwa_cache_version():
	"""Derives a version string from code mtimes so any code edit auto-updates the PWA."""
	try:
		app_html = frappe.get_app_path("casecentral", "www", "casecentral_app.html")
		pwa_py = frappe.get_app_path("casecentral", "pwa.py")
		m1 = int(os.path.getmtime(app_html)) if os.path.exists(app_html) else 0
		m2 = int(os.path.getmtime(pwa_py)) if os.path.exists(pwa_py) else 0
		return f"casecentral-pwa-{m1}-{m2}"
	except Exception:
		return "casecentral-pwa-v2"


SERVICE_WORKER_TEMPLATE = r"""
const CACHE_NAME = '__CACHE_VERSION__';
const APP_SHELL_URLS = [
  '/casecentral-app',
  '/assets/casecentral/manifest.webmanifest',
  '/assets/casecentral/images/pwa-192x192.png',
  '/assets/casecentral/images/pwa-512x512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return Promise.allSettled(
        APP_SHELL_URLS.map((url) => cache.add(url).catch(() => null))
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

  // Never cache API calls or authentication endpoints so Desk & PWA stay 100% synced
  if (url.pathname.startsWith('/api/')) {
    return;
  }

  // Network-first for HTML navigation & Case Central assets so code updates appear immediately
  if (req.mode === 'navigate' || url.pathname === '/casecentral-app' || url.pathname === '/pwa' || url.pathname.startsWith('/assets/casecentral/')) {
    event.respondWith(
      fetch(req, { cache: 'no-store' })
        .then((res) => {
          if (res && res.status === 200) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req).then((cached) => cached || caches.match('/casecentral-app')))
    );
  }
});
""".strip()


@frappe.whitelist(allow_guest=True)
def service_worker():
	"""Serves the Case Central PWA Service Worker with root scope and auto-versioning."""
	sw_code = SERVICE_WORKER_TEMPLATE.replace("__CACHE_VERSION__", _get_pwa_cache_version())
	return Response(
		sw_code,
		mimetype="application/javascript",
		headers={
			"Service-Worker-Allowed": "/casecentral-app",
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
			{"doctype": "Customer", "label": "Clients", "icon": "user-check"},
			{"doctype": "Contact", "label": "Contacts", "icon": "contact"},
			{"doctype": "Customer Group", "label": "Client Groups", "icon": "users"},
			{"doctype": "Territory", "label": "Territories", "icon": "map-pin"},
		],
	},
	{
		"id": "matters",
		"title": "Matter Management",
		"icon": "scale",
		"doctypes": [
			{"doctype": "Matter", "label": "Matters", "icon": "briefcase"},
			{"doctype": "Task", "label": "Tasks", "icon": "check-square"},
			{"doctype": "Legal Service Entry", "label": "Legal Service Entries", "icon": "file-plus"},
			{"doctype": "Issue", "label": "Support Issues", "icon": "life-buoy"},
		],
	},
	{
		"id": "cases",
		"title": "Case Management",
		"icon": "gavel",
		"doctypes": [
			{"doctype": "Case", "label": "Cases", "icon": "gavel"},
			{"doctype": "Caveat", "label": "Caveats", "icon": "alert-circle"},
			{"doctype": "Court", "label": "Courts", "icon": "landmark"},
			{"doctype": "Case Type", "label": "Case Types", "icon": "tag"},
			{"doctype": "Case Stage", "label": "Case Stages", "icon": "layers"},
			{"doctype": "Nature of Case", "label": "Nature of Case", "icon": "list"},
			{"doctype": "Nature of Disposal", "label": "Nature of Disposal", "icon": "check-circle"},
			{"doctype": "Causelist Court", "label": "Causelist Courts", "icon": "landmark"},
			{"doctype": "High Court", "label": "High Courts", "icon": "building"},
		],
	},
	{
		"id": "appointments",
		"title": "Appointments",
		"icon": "calendar",
		"doctypes": [
			{"doctype": "Customer Appointment", "label": "Appointments", "icon": "calendar"},
			{"doctype": "Lawyer Schedule", "label": "Lawyer Schedules", "icon": "clock"},
			{"doctype": "Meeting Room", "label": "Meeting Rooms", "icon": "door-open"},
			{"doctype": "Appointment Type", "label": "Appointment Types", "icon": "bookmark"},
			{"doctype": "Timesheet", "label": "Timesheets", "icon": "timer"},
			{"doctype": "Employee", "label": "Employees", "icon": "user"},
		],
	},
	{
		"id": "file-movement",
		"title": "File Movement & Operations",
		"icon": "folder-sync",
		"doctypes": [
			{"doctype": "File Movement", "label": "File Movements", "icon": "folder-sync"},
			{"doctype": "Document Outward", "label": "Document Outward", "icon": "send"},
		],
	},
	{
		"id": "legal-templates",
		"title": "Legal Documents & AI",
		"icon": "file-text",
		"doctypes": [
			{"doctype": "Legal Templates", "label": "Legal Templates (AI)", "icon": "sparkles"},
			{"doctype": "Legal Notice", "label": "Legal Notices", "icon": "mail"},
			{"doctype": "Postal Order", "label": "Postal Orders", "icon": "package"},
		],
	},
	{
		"id": "billing",
		"title": "Legal Services & Billing",
		"icon": "receipt",
		"doctypes": [
			{"doctype": "Legal Service", "label": "Legal Services", "icon": "sliders"},
			{"doctype": "Sales Invoice", "label": "Sales Invoices", "icon": "file-spreadsheet"},
			{"doctype": "Payment Entry", "label": "Payment Entries", "icon": "credit-card"},
			{"doctype": "Purchase Invoice", "label": "Purchase Invoices", "icon": "file-minus"},
		],
	},
	{
		"id": "library",
		"title": "Law Library",
		"icon": "book-open",
		"doctypes": [
			{"doctype": "Book", "label": "Books", "icon": "book"},
			{"doctype": "Lend Book", "label": "Lend Books", "icon": "book-up"},
			{"doctype": "Book Type", "label": "Book Types", "icon": "bookmark"},
			{"doctype": "Item", "label": "Library Items", "icon": "package"},
		],
	},
	{
		"id": "quality",
		"title": "Quality Assurance",
		"icon": "shield-check",
		"doctypes": [
			{"doctype": "Quality Goal", "label": "Quality Goals", "icon": "target"},
			{"doctype": "Quality Review", "label": "Quality Reviews", "icon": "clipboard-check"},
		],
	},
	{
		"id": "setup",
		"title": "Masters & Setup",
		"icon": "settings",
		"doctypes": [
			{"doctype": "Matter Type", "label": "Matter Types", "icon": "folder"},
			{"doctype": "Service Type", "label": "Service Types", "icon": "layers"},
			{"doctype": "Service", "label": "Services", "icon": "briefcase"},
			{"doctype": "File Type", "label": "File Types", "icon": "file"},
			{"doctype": "Task Type", "label": "Task Types", "icon": "tag"},
			{"doctype": "Project Template", "label": "Matter Templates", "icon": "copy"},
			{"doctype": "Branch", "label": "Branches", "icon": "git-branch"},
			{"doctype": "Case Central Settings", "label": "Case Central Settings", "icon": "settings"},
		],
	},
]


def _safe_count(doctype, filters=None):
	if not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
		return 0
	try:
		return frappe.db.count(doctype, filters=filters or {})
	except Exception:
		return 0


@frappe.whitelist()
def get_pwa_bootstrap():
	"""Returns permitted modules, doctypes, user info, and firm branding for the PWA."""
	from casecentral.utils import get_firm_branding

	permitted_modules = []
	for mod in MODULE_CATALOG:
		if not mod["doctypes"]:
			permitted_modules.append(mod)
			continue
		allowed_dts = []
		for dt_info in mod["doctypes"]:
			dt = dt_info["doctype"]
			if frappe.db.exists("DocType", dt) and frappe.has_permission(dt, "read"):
				allowed_dts.append({
					**dt_info,
					"can_create": bool(frappe.has_permission(dt, "create")),
					"can_write": bool(frappe.has_permission(dt, "write")),
					"is_single": bool(frappe.get_meta(dt).issingle),
				})
		if allowed_dts:
			permitted_modules.append({**mod, "doctypes": allowed_dts})

	# Dynamically include any DocTypes generated via Legal Templates
	if frappe.db.exists("DocType", "Legal Templates"):
		generated_dts = frappe.get_all(
			"Legal Templates",
			filters={"related_doctype": ["is", "set"]},
			fields=["related_doctype", "template_name"],
		)
		known_dts = {d["doctype"] for m in permitted_modules for d in m["doctypes"]}
		extra_dts = []
		for row in generated_dts:
			dt = row.related_doctype
			if dt and dt not in known_dts and frappe.db.exists("DocType", dt) and frappe.has_permission(dt, "read"):
				known_dts.add(dt)
				extra_dts.append({
					"doctype": dt,
					"label": row.template_name or dt,
					"icon": "file-check",
					"can_create": bool(frappe.has_permission(dt, "create")),
					"can_write": bool(frappe.has_permission(dt, "write")),
					"is_single": False,
				})
		if extra_dts:
			for m in permitted_modules:
				if m["id"] == "legal-templates":
					m["doctypes"].extend(extra_dts)
					break

	user_doc = frappe.get_cached_doc("User", frappe.session.user)
	return {
		"user": {
			"name": frappe.session.user,
			"full_name": user_doc.full_name or frappe.session.user,
			"user_image": user_doc.user_image,
		},
		"branding": get_firm_branding(),
		"modules": permitted_modules,
	}


@frappe.whitelist()
def get_dashboard_summary():
	"""Returns live KPIs, upcoming hearings, and recent matters/cases for the PWA dashboard."""
	today_str = today()
	next_week = add_days(today_str, 7)

	kpis = {
		"clients_count": _safe_count("Customer", {"disabled": 0}),
		"total_matters": _safe_count("Matter", {"status": ["!=", "Cancelled"]}),
		"active_matters": _safe_count("Matter", {"status": ["in", ["Open", "Working", "Pending"]]}),
		"active_cases": _safe_count("Case", {"status": ["in", ["Pending", "InProgress"]]}),
		"open_tasks": _safe_count("Task", {"status": ["in", ["Open", "Working", "Pending Review"]]}),
		"completed_tasks": _safe_count("Task", {"status": "Completed"}),
		"files_out": _safe_count("File Movement", {"status": ["in", ["Taken Away", "Taken Away / Incoming Created", "Incoming Created", "Missing Files"]], "docstatus": 1}),
		"appointments": _safe_count("Customer Appointment", {"status": ["in", ["Scheduled", "Open", "In-Progress"]]}),
		"legal_templates": _safe_count("Legal Templates"),
	}

	def _group_counts(dt, field, extra_filters=None):
		if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
			return []
		try:
			rows = frappe.get_list(
				dt,
				filters=extra_filters or {},
				fields=[f"{field} as label", "count(name) as value"],
				group_by=field,
				order_by="count(name) desc",
				limit=8,
			)
			return [{"label": r.label or "Unassigned", "value": int(r.value or 0)} for r in rows]
		except Exception:
			return []

	charts = {
		"matter_summary": _group_counts("Matter", "status"),
		"task_summary": _group_counts("Task", "status"),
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


@frappe.whitelist()
def get_doctype_records(doctype, search=None, filters=None, limit=30, offset=0):
	"""Lists records for any permitted Case Central DocType with search and list-view columns."""
	if not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType {0} not found").format(doctype))
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted to read {0}").format(doctype), frappe.PermissionError)

	meta = frappe.get_meta(doctype)
	if meta.issingle:
		doc = frappe.get_doc(doctype)
		return {
			"is_single": True,
			"doc": doc.as_dict(),
			"columns": [],
			"records": [],
		}

	parsed_filters = {}
	if filters:
		parsed_filters = json.loads(filters) if isinstance(filters, str) else filters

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
	if search and search.strip():
		term = f"%{search.strip()}%"
		or_filters = [["name", "like", term]]
		for df in meta.fields:
			if df.fieldtype in ("Data", "Link", "Select", "Small Text") and (df.in_list_view or df.in_standard_filter or df.fieldname == meta.title_field):
				or_filters.append([df.fieldname, "like", term])
				if len(or_filters) >= 6:
					break

	records = frappe.get_list(
		doctype,
		filters=parsed_filters,
		or_filters=or_filters,
		fields=list_fields[:10],
		order_by="modified desc",
		limit_start=int(offset),
		limit_page_length=min(int(limit), 100),
	)

	return {
		"is_single": False,
		"is_submittable": bool(meta.is_submittable),
		"title_field": meta.title_field or "name",
		"columns": columns,
		"records": records,
		"can_create": bool(frappe.has_permission(doctype, "create")),
	}


@frappe.whitelist()
def get_doctype_meta_and_doc(doctype, name=None):
	"""Returns editable field schema and optional document data for the PWA form drawer."""
	if not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType {0} not found").format(doctype))

	ptype = "read" if name else "create"
	if not frappe.has_permission(doctype, ptype):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	meta = frappe.get_meta(doctype)
	fields = []
	supported_types = {
		"Data", "Link", "Dynamic Link", "Select", "Date", "Datetime", "Time", "Int", "Float",
		"Currency", "Percent", "Check", "Small Text", "Text", "Long Text",
		"Text Editor", "Phone", "Read Only", "Attach", "Attach Image", "Barcode",
		"Color", "Rating", "Section Break", "Column Break", "Tab Break",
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
	connected = []
	if name:
		doc = frappe.get_doc(doctype, name)
		doc.check_permission("read")
		doc_dict = doc.as_dict()
		if frappe.db.exists("DocType", "Legal Templates"):
			linked_templates = frappe.get_list(
				"Legal Templates",
				filters={"related_doctype": doctype},
				fields=["name", "template_name", "template_file"],
			)
		# Gather connected records from DocType links
		seen_links = set()
		for lk in (meta.links or []):
			lt = lk.link_doctype
			lf = lk.link_fieldname
			if not lt or not lf or (lt, lf) in seen_links:
				continue
			seen_links.add((lt, lf))
			if frappe.db.exists("DocType", lt) and frappe.has_permission(lt, "read"):
				try:
					linked_rows = frappe.get_list(
						lt,
						filters={lf: name},
						fields=["name"],
						limit=8,
						order_by="modified desc",
					)
					connected.append({
						"doctype": lt,
						"fieldname": lf,
						"items": [r.name for r in linked_rows],
						"can_create": bool(frappe.has_permission(lt, "create")),
					})
				except Exception:
					pass
	elif meta.issingle:
		doc = frappe.get_doc(doctype)
		doc.check_permission("read")
		doc_dict = doc.as_dict()

	for df in meta.fields:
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
			child_tables.append({
				"fieldname": df.fieldname,
				"label": df.label or df.fieldname,
				"options": df.options,
				"depends_on": df.depends_on or "",
				"allow_on_submit": bool(df.allow_on_submit),
				"read_only": bool(df.read_only),
				"read_only_depends_on": df.read_only_depends_on or "",
				"columns": child_cols,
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
		"connected": connected,
		"linked_templates": linked_templates,
		"can_write": bool(frappe.has_permission(doctype, "write")),
		"can_submit": bool(meta.is_submittable and frappe.has_permission(doctype, "submit")),
		"can_cancel": bool(meta.is_submittable and frappe.has_permission(doctype, "cancel")),
	}


@frappe.whitelist()
def save_pwa_doc(doctype, doc_data):
	"""Creates or updates a document from the PWA form drawer with permission enforcement."""
	if isinstance(doc_data, str):
		doc_data = json.loads(doc_data)

	meta = frappe.get_meta(doctype)
	name = doc_data.get("name")

	if meta.issingle:
		if not frappe.has_permission(doctype, "write"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		doc = frappe.get_doc(doctype)
		doc.update(doc_data)
		doc.save()
	elif name and frappe.db.exists(doctype, name):
		doc = frappe.get_doc(doctype, name)
		doc.check_permission("write")
		doc.update(doc_data)
		doc.save()
	else:
		if not frappe.has_permission(doctype, "create"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		doc = frappe.new_doc(doctype)
		doc.update(doc_data)
		doc.insert()

	frappe.db.commit()
	return {"status": "success", "name": doc.name, "doc": doc.as_dict()}


@frappe.whitelist()
def submit_or_cancel_pwa_doc(doctype, name, action):
	"""Submits or cancels a submittable document from the PWA."""
	doc = frappe.get_doc(doctype, name)
	if action == "submit":
		doc.check_permission("submit")
		doc.submit()
	elif action == "cancel":
		doc.check_permission("cancel")
		doc.cancel()
	else:
		frappe.throw(_("Invalid action"))

	frappe.db.commit()
	return {"status": "success", "doc": doc.as_dict()}


@frappe.whitelist()
def get_case_diary(from_date=None, to_date=None, court=None):
	"""Returns Case Diary hearing schedule for the PWA Reports view."""
	if not frappe.has_permission("Case", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = {}
	if from_date and to_date:
		filters["next_hearing_date"] = ["between", [from_date, to_date]]
	elif from_date:
		filters["next_hearing_date"] = [">=", from_date]
	else:
		filters["next_hearing_date"] = [">=", today()]

	if court:
		filters["court"] = court

	return frappe.get_list(
		"Case",
		filters=filters,
		fields=[
			"name", "case_title", "court", "case_type", "case_no",
			"next_hearing_date", "status", "petitioner", "respondent", "matter",
		],
		order_by="next_hearing_date asc",
		limit=100,
	)


@frappe.whitelist()
def lookup_barcode_for_pwa(barcode):
	"""Resolves a scanned barcode or ID to a Case or Matter for File Movement in the PWA."""
	if not frappe.has_permission("File Movement", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	code = (barcode or "").strip()
	if not code:
		return {"found": False}

	if frappe.db.exists("Case", code):
		case_doc = frappe.db.get_value("Case", code, ["name", "case_title", "matter", "status"], as_dict=True)
		return {"found": True, "type": "Case", "record": case_doc}

	if frappe.db.exists("Matter", code):
		matter_doc = frappe.db.get_value("Matter", code, ["name", "customer_name", "status"], as_dict=True)
		return {"found": True, "type": "Matter", "record": matter_doc}

	return {"found": False, "message": _("No Case or Matter matched '{0}'").format(code)}


@frappe.whitelist()
def search_link_options(doctype, txt="", filters=None):
	"""Returns quick Link field suggestions for mobile/desktop PWA form inputs."""
	if not doctype or not frappe.db.exists("DocType", doctype):
		return []
	if not frappe.has_permission(doctype, "read"):
		return []

	parsed_filters = None
	if filters:
		parsed_filters = json.loads(filters) if isinstance(filters, str) else filters

	meta = frappe.get_meta(doctype)
	fields = ["name"]
	if meta.title_field and meta.title_field != "name":
		fields.append(meta.title_field)

	or_filters = None
	if txt and txt.strip():
		term = f"%{txt.strip()}%"
		or_filters = [["name", "like", term]]
		if meta.title_field and meta.title_field != "name":
			or_filters.append([meta.title_field, "like", term])

	rows = frappe.get_list(doctype, filters=parsed_filters, or_filters=or_filters, fields=fields, limit=20, order_by="modified desc")
	return [
		{
			"value": r.get("name"),
			"label": r.get(meta.title_field) if (meta.title_field and r.get(meta.title_field) and r.get(meta.title_field) != r.get("name")) else r.get("name"),
		}
		for r in rows
	]


@frappe.whitelist()
def file_movement_pwa_action(name, action, items=None):
	"""Executes File Movement lifecycle actions (create_incoming, cancel_incoming, scan) from PWA."""
	if not frappe.has_permission("File Movement", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	from casecentral.case_central.doctype.file_movement import file_movement as fm_mod
	if action == "create_incoming":
		return fm_mod.create_incoming(name)
	elif action == "cancel_incoming":
		return fm_mod.cancel_incoming(name)
	elif action == "scan":
		return fm_mod.get_scan_information(items or "")
	else:
		frappe.throw(_("Invalid File Movement action"))


@frappe.whitelist()
def get_pwa_calendar_events(doctype, start, end):
	"""Returns calendar events for Case or Customer Appointment in the PWA."""
	if doctype == "Case":
		if not frappe.has_permission("Case", "read"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		from casecentral.case_central.doctype.case.case import get_events
		return get_events(start, end)
	elif doctype == "Customer Appointment":
		if not frappe.has_permission("Customer Appointment", "read"):
			frappe.throw(_("Not permitted"), frappe.PermissionError)
		from casecentral.case_central.doctype.customer_appointment.customer_appointment import get_events
		return get_events(start, end)
	return []


@frappe.whitelist()
def get_matter_billing_info(matter):
	"""Returns Matter billing summary (total billing, unpaid, advances) matching Desk."""
	if not frappe.has_permission("Matter", "read", doc=matter):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	doc = frappe.get_doc("Matter", matter)
	return doc.get_billing_info()


@frappe.whitelist()
def get_uninvoced_services_for_invoice(matter, company=None):
	"""Returns uninvoiced Legal Service Entries for a Matter matching Sales Invoice Desk dialog."""
	if not frappe.has_permission("Sales Invoice", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from casecentral.utils import get_uninvoced_legal_services
	if not company:
		company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company")
	return get_uninvoced_legal_services(matter, company)


@frappe.whitelist()
def add_legal_services_to_invoice(invoice_name=None, matter=None, checked_values=None):
	"""Appends selected Legal Service Entries onto a draft Sales Invoice via set_legal_services."""
	if not frappe.has_permission("Sales Invoice", "write"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	parsed = json.loads(checked_values) if isinstance(checked_values, str) else (checked_values or [])
	if invoice_name:
		doc = frappe.get_doc("Sales Invoice", invoice_name)
	else:
		doc = frappe.new_doc("Sales Invoice")
		if matter:
			doc.matter = matter
			doc.customer = frappe.db.get_value("Matter", matter, "customer")
	if matter and not doc.get("matter"):
		doc.matter = matter
	doc.set("items", [])
	doc.set_legal_services(parsed)
	doc.save()
	return {"name": doc.name}


@frappe.whitelist()
def get_case_stages_for_service(service=None, txt=""):
	"""Returns Case Stages allowed for a Service matching Case Desk set_query."""
	from casecentral.case_central.doctype.case.case import get_case_stage
	rows = get_case_stage("Case Stage", txt or "", "name", 0, 30, {"service": service} if service else {})
	return [{"value": r[0], "label": r[0]} for r in (rows or [])]


@frappe.whitelist()
def get_pwa_report_meta(report_name):
	"""Returns filter metadata and default filter values for Case Central reports."""
	today_str = today()
	default_company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company") or ""
	if report_name == "Case Diary":
		return {
			"filters": [
				{"fieldname": "from_date", "label": "From Date", "fieldtype": "Date", "default": today_str, "reqd": 1},
				{"fieldname": "to_date", "label": "To Date", "fieldtype": "Date", "default": today_str, "reqd": 1},
				{"fieldname": "service", "label": "Service", "fieldtype": "Link", "options": "Service"},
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
		return {
			"filters": [
				{"fieldname": "company", "label": "Company", "fieldtype": "Link", "options": "Company", "default": default_company, "reqd": 1},
				{"fieldname": "report", "label": "Report Type", "fieldtype": "Select", "options": ["Task", "Matter", "Case"], "default": "Task", "reqd": 1},
				{"fieldname": "filter_based_on", "label": "Filter Based On", "fieldtype": "Select", "options": ["Calendar Year", "Date Range", "Fiscal Year"], "default": "Calendar Year", "reqd": 1},
				{"fieldname": "periodicity", "label": "Periodicity", "fieldtype": "Select", "options": ["Monthly", "Quarterly", "Half-Yearly", "Yearly"], "default": "Monthly", "reqd": 1},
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


@frappe.whitelist()
def run_pwa_report(report_name, filters=None):
	"""Runs any of the Case Central Query/Script Reports inside the PWA."""
	allowed_reports = {
		"Case Diary",
		"Case Central Metrics",
		"Court Matters without Case",
		"Matter Analytics",
		"Case Task List",
	}
	if report_name not in allowed_reports:
		frappe.throw(_("Report {0} is not supported in PWA").format(report_name))

	if not frappe.db.exists("Report", report_name):
		frappe.throw(_("Report {0} not found").format(report_name))

	from frappe.desk.query_report import run as run_report
	parsed_filters = json.loads(filters) if isinstance(filters, str) else (filters or {})
	meta_info = get_pwa_report_meta(report_name)
	for fdef in meta_info.get("filters", []):
		fn = fdef["fieldname"]
		if (fn not in parsed_filters or parsed_filters.get(fn) in (None, "")) and fdef.get("default") not in (None, ""):
			parsed_filters[fn] = fdef["default"]
		# Case Diary expects list for MultiSelectList fields if provided as string
		if report_name in ("Case Diary", "Court Matters without Case") and fn in ("service", "case_stage", "status"):
			val = parsed_filters.get(fn)
			if isinstance(val, str):
				parsed_filters[fn] = [val] if val.strip() else []

	res = run_report(report_name, filters=parsed_filters)
	return {
		"columns": res.get("columns") or [],
		"result": res.get("result") or [],
	}
