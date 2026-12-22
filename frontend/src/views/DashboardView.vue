<template>
	<BaseLayout pageTitle="Case Central Dashboard" :showBack="true" :refreshable="true" @refresh="refreshAll">
		<template #body>
			<div class="p-4 space-y-5">
				<!-- KPI Grid -->
				<div class="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
					<button
						v-for="kpi in kpiCards"
						:key="kpi.doctype"
						type="button"
						class="bg-white rounded-xl border border-gray-200 p-3.5 text-left shadow-sm active:scale-[0.98] transition"
						@click="openList(kpi.doctype)"
					>
						<div class="text-xs font-medium text-gray-500 truncate">{{ kpi.label }}</div>
						<div class="mt-1 text-2xl font-bold text-gray-900">
							{{ kpi.value }}
							<span v-if="kpi.sub !== undefined" class="text-xs font-normal text-gray-400">
								/ {{ kpi.sub }}
							</span>
						</div>
					</button>
				</div>

				<!-- Summary Charts -->
				<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
					<div
						v-for="chart in chartCards"
						:key="chart.title"
						class="bg-white rounded-xl border border-gray-200 p-4 shadow-sm"
					>
						<div class="text-sm font-semibold text-gray-900 mb-3">{{ chart.title }}</div>
						<div v-if="chart.rows.length" class="space-y-2.5">
							<div v-for="row in chart.rows" :key="row.label">
								<div class="flex justify-between text-xs mb-1">
									<span class="text-gray-600 truncate pr-2">{{ row.label }}</span>
									<span class="font-semibold text-gray-900">{{ row.value }}</span>
								</div>
								<div class="h-1.5 bg-gray-100 rounded-full overflow-hidden">
									<div
										class="h-full rounded-full"
										:style="{
											width: `${Math.round((row.value / chart.max) * 100)}%`,
											backgroundColor: chart.color,
										}"
									/>
								</div>
							</div>
						</div>
						<div v-else class="text-xs text-gray-400">No data yet</div>
					</div>
				</div>

				<!-- Upcoming Hearings (Next 7 Days) -->
				<div class="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
					<div class="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
						<span class="text-sm font-semibold text-gray-900">
							Upcoming Hearings (7 Days)
						</span>
						<button
							type="button"
							class="text-xs font-medium text-blue-600 hover:underline"
							@click="router.push({ name: 'Reports' })"
						>
							Case Diary
						</button>
					</div>

					<div v-if="upcomingHearings.length" class="divide-y divide-gray-100">
						<button
							v-for="c in upcomingHearings"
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
									{{ c.court || "—" }} · {{ c.customer_name || c.name }}
								</div>
							</div>
							<div class="text-right shrink-0 space-y-1">
								<div class="text-xs font-medium text-gray-700">
									{{ formatDate(c.next_hearing_date) }}
								</div>
								<StatusBadge :status="c.status" doctype="Case" />
							</div>
						</button>
					</div>
					<EmptyState
						v-else
						icon="calendar"
						message="No hearings in the next 7 days"
					/>
				</div>

				<!-- Recent Matters -->
				<div class="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
					<div class="px-4 py-3 border-b border-gray-100 flex items-center justify-between">
						<span class="text-sm font-semibold text-gray-900">Recent Matters</span>
						<button
							type="button"
							class="text-xs font-medium text-blue-600 hover:underline"
							@click="openList('Matter')"
						>
							View All
						</button>
					</div>
					<div v-if="recentMatters.length" class="divide-y divide-gray-100">
						<button
							v-for="m in recentMatters"
							:key="m.name"
							type="button"
							class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-gray-50"
							@click="openDoc('Matter', m.name)"
						>
							<div class="min-w-0">
								<div class="text-sm font-semibold text-gray-900 truncate">
									{{ m.customer_name || m.name }}
								</div>
								<div class="text-xs text-gray-500 truncate mt-0.5">
									{{ m.name }} · {{ m.service || m.matter_type || "Matter" }}
								</div>
							</div>
							<StatusBadge :status="m.status" doctype="Matter" />
						</button>
					</div>
					<EmptyState v-else icon="folder" message="No recent matters" />
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { computed, onMounted } from "vue"
import { useRouter } from "vue-router"
import BaseLayout from "@/components/BaseLayout.vue"
import StatusBadge from "@/components/StatusBadge.vue"
import EmptyState from "@/components/EmptyState.vue"
import { dashboardResource, refreshDashboardIfStale } from "@/data/bootstrap"
import { formatDate } from "@/utils/format"

const router = useRouter()

const kpis = computed(() => dashboardResource.data?.kpis || {})
const upcomingHearings = computed(() => dashboardResource.data?.upcoming_hearings || [])
const recentMatters = computed(() => dashboardResource.data?.recent_matters || [])

const kpiCards = computed(() => [
	{ doctype: "Customer", label: "Clients", value: kpis.value.clients_count ?? 0 },
	{
		doctype: "Matter",
		label: "Matters",
		value: kpis.value.active_matters ?? 0,
		sub: kpis.value.total_matters ?? 0,
	},
	{ doctype: "Case", label: "Active Cases", value: kpis.value.active_cases ?? 0 },
	{
		doctype: "Task",
		label: "Open Tasks",
		value: kpis.value.open_tasks ?? 0,
		sub: kpis.value.completed_tasks ?? 0,
	},
	{ doctype: "File Movement", label: "Files Out", value: kpis.value.files_out ?? 0 },
	{ doctype: "Customer Appointment", label: "Appointments", value: kpis.value.appointments ?? 0 },
])

const chartCards = computed(() => {
	const c = dashboardResource.data?.charts || {}
	const mk = (title, rows, color) => ({
		title,
		rows: rows || [],
		max: Math.max(1, ...(rows || []).map((r) => Number(r.value || 0))),
		color,
	})
	return [
		mk("Matter Summary", c.matter_summary, "#2563eb"),
		mk("Task Summary", c.task_summary, "#10b981"),
		mk("Matter by Service", c.matter_by_service, "#8b5cf6"),
		mk("Case by Courts", c.case_by_courts, "#f59e0b"),
	]
})

function openList(doctype) {
	router.push({ name: "DoctypeList", params: { doctype } })
}

function openDoc(doctype, name) {
	router.push({ name: "DocFormEdit", params: { doctype, name } })
}

async function refreshAll(done) {
	await refreshDashboardIfStale(true)
	if (typeof done === "function") done()
}

onMounted(() => {
	refreshDashboardIfStale(false)
})
</script>
