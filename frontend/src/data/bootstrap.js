import { createResource } from "@/utils/frappe"

export const bootstrapResource = createResource({
	url: "casecentral.pwa.get_pwa_bootstrap",
	cache: "casecentral:bootstrap",
})

export function hydrateBootstrapFromBoot() {
	const bootData = window.frappe?.boot?.pwa_bootstrap
	if (bootData && !bootstrapResource.data) {
		bootstrapResource.setData(bootData)
	}
}

let lastDashboardFetchAt = 0

export const dashboardResource = createResource({
	url: "casecentral.pwa.get_dashboard_summary",
	cache: "casecentral:dashboard",
	onSuccess() {
		lastDashboardFetchAt = Date.now()
	},
})

export function refreshDashboardIfStale(force = false) {
	if (force || !dashboardResource.data || Date.now() - lastDashboardFetchAt > 30000) {
		return dashboardResource.reload()
	}
	return Promise.resolve(dashboardResource.data)
}
