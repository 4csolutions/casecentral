import { createResource, call } from "@/utils/frappe"

let cachedRavenChannels = null
let cachedRavenChannelsAt = 0

export async function getCachedRavenChannels(force = false) {
	if (!force && cachedRavenChannels && Date.now() - cachedRavenChannelsAt < 300000) {
		return cachedRavenChannels
	}
	const res = await call("casecentral.pwa.get_raven_channels")
	cachedRavenChannels = Array.isArray(res) ? res : []
	cachedRavenChannelsAt = Date.now()
	return cachedRavenChannels
}

export function getPeekRavenChannels() {
	if (cachedRavenChannels && Date.now() - cachedRavenChannelsAt < 300000) {
		return cachedRavenChannels
	}
	return null
}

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
let lastHomeTodayFetchAt = 0

export const homeTodayResource = createResource({
	url: "casecentral.pwa.get_home_today",
	cache: "casecentral:home_today",
	onSuccess() {
		lastHomeTodayFetchAt = Date.now()
	},
})

export function refreshHomeTodayIfStale(force = false) {
	if (force || !homeTodayResource.data || Date.now() - lastHomeTodayFetchAt > 30000) {
		return homeTodayResource.reload()
	}
	return Promise.resolve(homeTodayResource.data)
}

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
