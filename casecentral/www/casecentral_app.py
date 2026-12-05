import frappe


def get_context(context):
	context.no_cache = 1
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.is_guest = frappe.session.user == "Guest"
	context.user = frappe.session.user

	from casecentral.utils import get_firm_branding
	context.branding = get_firm_branding()
