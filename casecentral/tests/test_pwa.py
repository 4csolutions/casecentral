# Copyright (c) 2026, 4C Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase

from casecentral import pwa


class TestCaseCentralPWA(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def test_service_worker_does_not_cache_auth_shell(self):
		resp = pwa.service_worker()
		self.assertEqual(resp.mimetype, "application/javascript")
		self.assertEqual(resp.headers.get("Service-Worker-Allowed"), "/casecentral")
		body = resp.get_data(as_text=True)
		self.assertNotIn("'/casecentral'", body)
		self.assertNotIn("'/casecentral-app'", body)
		self.assertIn("'/assets/casecentral/frontend/manifest.webmanifest'", body)

	def test_bootstrap_respects_permissions(self):
		frappe.set_user("Administrator")
		boot = pwa.get_pwa_bootstrap()
		self.assertEqual(boot["user"]["name"], "Administrator")
		self.assertTrue(any(m["id"] == "overview" for m in boot["modules"]))

		frappe.set_user("Guest")
		guest_boot = pwa.get_pwa_bootstrap()
		guest_dts = [d["doctype"] for m in guest_boot["modules"] for d in m.get("doctypes", [])]
		self.assertNotIn("Case", guest_dts)
		self.assertNotIn("Matter", guest_dts)

	def test_dashboard_summary_runs_sql_aggregation(self):
		frappe.set_user("Administrator")
		# Verify _safe_count uses Frappe v16 dict COUNT syntax without silently failing
		self.assertGreater(pwa._safe_count("User"), 0)
		summary = pwa.get_dashboard_summary()
		self.assertIn("kpis", summary)
		self.assertIn("charts", summary)
		for key in ("matter_summary", "task_summary", "matter_by_service", "case_by_courts"):
			self.assertIsInstance(summary["charts"][key], list)

	def test_get_doctype_records_permission_and_filter_sanitization(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			pwa.get_doctype_records("Case")

		frappe.set_user("Administrator")
		# Non-scalar filter operator injection should be safely ignored
		res = pwa.get_doctype_records("Case", filters={"name": ["!=", ""]})
		self.assertFalse(res["is_single"])
		self.assertIsInstance(res["records"], list)

	def test_save_pwa_doc_enforces_permissions_and_strips_protected_fields(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			pwa.save_pwa_doc("Task", {"subject": "Unauthorized PWA Task"})

		meta = frappe.get_meta("Task")
		cleaned = pwa._sanitize_doc_payload(
			meta,
			{"subject": "Clean Task", "owner": "evil@example.com", "docstatus": 1},
			{0},
		)
		self.assertEqual(cleaned.get("subject"), "Clean Task")
		self.assertNotIn("owner", cleaned)
		self.assertNotIn("docstatus", cleaned)

	def test_run_pwa_report_enforces_permissions_no_bypass(self):
		frappe.set_user("Administrator")
		with self.assertRaises(frappe.ValidationError):
			pwa.run_pwa_report("Unsupported Report")

		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			pwa.run_pwa_report("Case Diary")

	def test_search_pwa_everything_min_length_and_permissions(self):
		frappe.set_user("Administrator")
		self.assertEqual(pwa.search_pwa_everything("a"), [])

		frappe.set_user("Guest")
		self.assertEqual(pwa.search_pwa_everything("Case"), [])

	def test_case_stages_requires_permission(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			pwa.get_case_stages_for_service()

	def test_raven_document_link_override(self):
		from types import SimpleNamespace

		prev_req = getattr(frappe.local, "request", None)
		try:
			# Mobile UA -> PWA route
			frappe.local.request = SimpleNamespace(
				headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8) Mobile"}
			)
			self.assertEqual(
				pwa.get_raven_document_link("Case", "CASE-2026-0001"),
				"/casecentral/doctype/Case/CASE-2026-0001",
			)
			self.assertEqual(
				pwa.get_raven_document_link("File Movement", "FM-001"),
				"/casecentral/doctype/File%20Movement/FM-001",
			)
			self.assertIsNone(pwa.get_raven_document_link("User", "Administrator"))

			# Desktop UA -> None (falls back to Frappe Desk)
			frappe.local.request = SimpleNamespace(
				headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/130.0"}
			)
			self.assertIsNone(pwa.get_raven_document_link("Case", "CASE-2026-0001"))
		finally:
			frappe.local.request = prev_req

	def test_send_raven_enforces_read_permission(self):
		frappe.set_user("Guest")
		with self.assertRaises((frappe.PermissionError, frappe.ValidationError)):
			pwa.send_raven_from_pwa("Case", "NON-EXISTENT", "general", "hello")
