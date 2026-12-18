import { createResource } from "frappe-ui"

export const bootstrapResource = createResource({
	url: "casecentral.pwa.get_pwa_bootstrap",
	cache: "casecentral:bootstrap",
})

export const dashboardResource = createResource({
	url: "casecentral.pwa.get_dashboard_summary",
	cache: "casecentral:dashboard",
})
