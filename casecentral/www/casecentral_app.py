import frappe
from frappe.utils.jinja_globals import is_rtl

no_cache = 1


def get_context(context):
	csrf_token = frappe.sessions.get_csrf_token()
	context.no_cache = 1
	context.csrf_token = csrf_token
	context.site_name = frappe.local.site
	context.boot = get_boot()
	return context


@frappe.whitelist(methods=["POST"], allow_guest=True)
def get_context_for_dev() -> dict:
	if not frappe.conf.developer_mode:
		frappe.throw(frappe._("This method is only meant for developer mode"))
	return get_boot()


def get_boot() -> dict:
	from casecentral.utils import get_firm_branding

	boot = {
		"site_name": frappe.local.site,
		"default_route": "/casecentral",
		"lang": frappe.local.lang,
		"layout_direction": "rtl" if is_rtl() else "ltr",
		"branding": get_firm_branding(),
	}
	if frappe.session.user and frappe.session.user != "Guest":
		from casecentral.pwa import get_pwa_bootstrap

		boot["pwa_bootstrap"] = get_pwa_bootstrap()
	return boot
