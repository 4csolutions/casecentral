<template>
	<BaseLayout :pageTitle="branding.app_title || 'Case Central'" :refreshable="true" @refresh="refreshAll">
		<template #body>
			<div class="p-4 space-y-5">
				<!-- Global Search -->
				<div class="relative">
					<div class="relative flex items-center">
						<FeatherIcon
							name="search"
							class="h-4 w-4 text-gray-400 absolute left-3 pointer-events-none"
						/>
						<input
							v-model="searchQuery"
							type="search"
							placeholder="Search Matter, Case No, Client, Task, or Feature..."
							class="w-full rounded-xl border border-gray-200 bg-white pl-9 pr-3 py-2.5 text-sm text-gray-900 placeholder-gray-400 shadow-sm focus:border-gray-900 focus:outline-none"
							@input="onSearchInput"
						/>
					</div>

					<div
						v-if="searchQuery.trim()"
						class="mt-2 rounded-xl border border-gray-200 bg-white shadow-md max-h-72 overflow-y-auto divide-y divide-gray-100"
					>
						<div v-if="searching && !allSearchHits.length" class="p-3 text-xs text-gray-500">
							Searching...
						</div>
						<div v-else-if="!allSearchHits.length" class="p-3 text-xs text-gray-500">
							No matching feature or record found.
						</div>
						<button
							v-for="(hit, idx) in allSearchHits"
							:key="idx"
							type="button"
							class="w-full px-3.5 py-2.5 flex items-center gap-3 text-left hover:bg-gray-50"
							@click="openSearchHit(hit)"
						>
							<FeatherIcon :name="hit.icon || 'file-text'" class="h-4 w-4 text-gray-400 shrink-0" />
							<div class="min-w-0 flex-1">
								<div class="text-sm font-medium text-gray-900 truncate">{{ hit.label }}</div>
								<div class="text-xs text-gray-500 truncate">{{ hit.sub }}</div>
							</div>
							<FeatherIcon name="chevron-right" class="h-4 w-4 text-gray-300 shrink-0" />
						</button>
					</div>
				</div>

				<!-- Quick Actions -->
				<div>
					<div class="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-2">
						Quick Actions
					</div>
					<div class="flex gap-2 overflow-x-auto hide-scrollbar pb-1">
						<Button
							v-for="qa in quickActions"
							:key="qa.doctype"
							variant="outline"
							size="sm"
							class="shrink-0 bg-white"
							@click="openNew(qa.doctype)"
						>
							<template #prefix>
								<FeatherIcon name="plus" class="h-3.5 w-3.5" />
							</template>
							{{ qa.label }}
						</Button>
					</div>
				</div>

				<!-- Today's Appointments -->
				<div class="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
					<div class="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
						<div class="flex items-center gap-2">
							<span class="text-sm font-semibold text-gray-900">
								Today's Appointments
							</span>
							<Badge v-if="todaysAppointments.length" theme="blue" variant="subtle" size="sm">
								{{ todaysAppointments.length }}
							</Badge>
						</div>
						<button
							type="button"
							class="text-xs font-medium text-blue-600 hover:underline"
							@click="openList('Customer Appointment')"
						>
							View All
						</button>
					</div>

					<div v-if="todaysAppointments.length" class="divide-y divide-gray-100">
						<button
							v-for="a in todaysAppointments"
							:key="a.name"
							type="button"
							class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-gray-50"
							@click="openDoc('Customer Appointment', a.name)"
						>
							<div class="min-w-0">
								<div class="text-sm font-semibold text-gray-900 truncate">
									{{ a.customer_name || a.customer || a.name }}
								</div>
								<div class="text-xs text-gray-500 truncate mt-0.5">
									{{ a.employee || a.name }}
								</div>
							</div>
							<div class="text-right shrink-0 space-y-1">
								<div v-if="a.appointment_time" class="text-xs font-medium text-gray-700">
									{{ String(a.appointment_time).slice(0, 5) }}
								</div>
								<StatusBadge :status="a.status" doctype="Customer Appointment" />
							</div>
						</button>
					</div>
					<EmptyState
						v-else
						icon="clock"
						message="No appointments scheduled for today"
					/>
				</div>

				<!-- Today's Hearings -->
				<div class="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
					<div class="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
						<div class="flex items-center gap-2">
							<span class="text-sm font-semibold text-gray-900">
								Today's Hearings
							</span>
							<Badge v-if="todaysHearings.length" theme="blue" variant="subtle" size="sm">
								{{ todaysHearings.length }}
							</Badge>
						</div>
						<button
							type="button"
							class="text-xs font-medium text-blue-600 hover:underline"
							@click="router.push({ name: 'Reports' })"
						>
							Case Diary
						</button>
					</div>

					<div v-if="todaysHearings.length" class="divide-y divide-gray-100">
						<button
							v-for="c in todaysHearings"
							:key="c.name"
							type="button"
							class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-gray-50"
							@click="openDoc('Case', c.name)"
						>
							<div class="min-w-0">
								<div class="text-sm font-semibold text-gray-900 truncate">
									{{ c.case_title || c.name }}
								</div>
								<div class="text-xs text-gray-500 truncate mt-0.5">
									{{ c.court || "—" }}
									<span v-if="c.case_stage"> · {{ c.case_stage }}</span>
									<span v-else-if="c.customer_name"> · {{ c.customer_name }}</span>
								</div>
							</div>
							<div class="text-right shrink-0 space-y-1">
								<StatusBadge :status="c.status" doctype="Case" />
							</div>
						</button>
					</div>
					<EmptyState
						v-else
						icon="calendar"
						message="No hearings scheduled for today"
					/>
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { ref, computed, inject, onMounted } from "vue"
import { useRouter } from "vue-router"
import { call } from "@/utils/frappe"
import BaseLayout from "@/components/BaseLayout.vue"
import StatusBadge from "@/components/StatusBadge.vue"
import EmptyState from "@/components/EmptyState.vue"
import { homeTodayResource, refreshHomeTodayIfStale } from "@/data/bootstrap"

const router = useRouter()
const boot = inject("$boot")

const searchQuery = ref("")
const recordHits = ref([])
const searching = ref(false)
let searchTimer = null

const branding = computed(() => boot?.data?.branding || {})
const todaysAppointments = computed(() => homeTodayResource.data?.todays_appointments || [])
const todaysHearings = computed(() => homeTodayResource.data?.todays_hearings || [])

const quickActions = [
	{ doctype: "Customer", label: "Client" },
	{ doctype: "Task", label: "Task" },
	{ doctype: "Case", label: "Case" },
	{ doctype: "Matter", label: "Matter" },
	{ doctype: "Customer Appointment", label: "Appointment" },
	{ doctype: "File Movement", label: "File Movement" },
]

const featureCatalog = computed(() => {
	const items = [
		{ label: "Case Central Dashboard", sub: "KPIs & Practice Analytics", icon: "bar-chart-2", route: { name: "Dashboard" } },
		{ label: "File Movement Scanner", sub: "Barcode & Camera Lookup", icon: "maximize", route: { name: "Scanner" } },
		{ label: "Generate Legal .docx", sub: "Legal Templates", icon: "file-text", route: { name: "GenerateDocx" } },
		{ label: "Case Diary", sub: "Report", icon: "calendar", route: { name: "Reports", query: { report: "Case Diary" } } },
		{ label: "Case Central Metrics", sub: "Report", icon: "bar-chart-2", route: { name: "Reports", query: { report: "Case Central Metrics" } } },
		{ label: "Court Matters without Case", sub: "Report", icon: "briefcase", route: { name: "Reports", query: { report: "Court Matters without Case" } } },
		{ label: "Matter Analytics", sub: "Report", icon: "pie-chart", route: { name: "Reports", query: { report: "Matter Analytics" } } },
	]
	for (const mod of boot?.data?.modules || []) {
		for (const dt of mod.doctypes || []) {
			items.push({
				label: dt.label || dt.doctype,
				sub: mod.title,
				icon: "folder",
				route: { name: "DoctypeList", params: { doctype: dt.doctype } },
			})
		}
	}
	return items
})

const allSearchHits = computed(() => {
	const q = searchQuery.value.trim().toLowerCase()
	if (!q) return []
	const featHits = featureCatalog.value
		.filter((it) => it.label.toLowerCase().includes(q) || it.sub.toLowerCase().includes(q))
		.slice(0, 6)
	const recHits = recordHits.value.map((r) => ({
		label: r.title,
		sub: r.subtitle || r.doctype,
		icon: "file-text",
		route: { name: "DocFormEdit", params: { doctype: r.doctype, name: r.name } },
	}))
	return [...featHits, ...recHits]
})

function onSearchInput() {
	const q = searchQuery.value.trim()
	clearTimeout(searchTimer)
	if (q.length < 2) {
		recordHits.value = []
		searching.value = false
		return
	}
	searching.value = true
	searchTimer = setTimeout(async () => {
		try {
			const res = await call("casecentral.pwa.search_pwa_everything", { query: q })
			if (searchQuery.value.trim() === q) {
				recordHits.value = Array.isArray(res) ? res : []
			}
		} catch (_) {
			recordHits.value = []
		} finally {
			searching.value = false
		}
	}, 240)
}

function openSearchHit(hit) {
	searchQuery.value = ""
	recordHits.value = []
	router.push(hit.route)
}

function openList(doctype) {
	router.push({ name: "DoctypeList", params: { doctype } })
}

function openNew(doctype) {
	router.push({ name: "DocFormNew", params: { doctype } })
}

function openDoc(doctype, name) {
	router.push({ name: "DocFormEdit", params: { doctype, name } })
}

async function refreshAll(done) {
	await refreshHomeTodayIfStale(true)
	if (typeof done === "function") done()
}

onMounted(() => {
	refreshHomeTodayIfStale(false)
})
</script>
