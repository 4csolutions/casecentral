<template>
	<BaseLayout pageTitle="Case Diary & Reports" :refreshable="true" @refresh="refreshReport">
		<template #body>
			<div class="p-4 space-y-4">
				<!-- Report Selector Pills -->
				<div class="flex gap-2 overflow-x-auto hide-scrollbar pb-1">
					<Button
						v-for="rep in reports"
						:key="rep"
						:variant="activeReport === rep ? 'solid' : 'outline'"
						size="sm"
						class="shrink-0"
						:class="activeReport !== rep ? 'bg-white' : ''"
						@click="selectReport(rep)"
					>
						{{ rep }}
					</Button>
				</div>

				<!-- Filters Card -->
				<div
					v-if="filterDefs.length"
					class="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3 shadow-sm"
				>
					<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
						<div v-for="f in filterDefs" :key="f.fieldname">
							<label class="block text-xs font-medium text-gray-600 mb-1">
								{{ f.label }}
							</label>
							<select
								v-if="f.fieldtype === 'Select'"
								v-model="filterValues[f.fieldname]"
								class="w-full rounded-lg border border-gray-300 bg-white px-2.5 py-2 text-sm text-gray-900"
								@change="runReport"
							>
								<option v-for="opt in f.options || []" :key="opt" :value="opt">
									{{ opt || "-- All --" }}
								</option>
							</select>
							<LinkField
								v-else-if="f.fieldtype === 'Link' && f.options"
								v-model="filterValues[f.fieldname]"
								:doctype="f.options"
								:filters="f.filters || null"
								:placeholder="`Select ${f.label}...`"
								@change="runReport"
							/>
							<input
								v-else
								v-model="filterValues[f.fieldname]"
								:type="f.fieldtype === 'Date' ? 'date' : 'text'"
								class="w-full rounded-lg border border-gray-300 bg-white px-2.5 py-2 text-sm text-gray-900"
								@change="runReport"
							/>
						</div>
					</div>
					<div class="flex justify-end">
						<Button variant="solid" size="sm" :loading="loading" @click="runReport">
							Run Report
						</Button>
					</div>
				</div>

				<!-- Loading / Error -->
				<div v-if="loading" class="bg-white rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-500">
					Running {{ activeReport }}...
				</div>

				<div v-else-if="errorMessage" class="rounded-xl bg-red-50 border border-red-200 p-4 text-sm text-red-700">
					{{ errorMessage }}
				</div>

				<!-- Case Diary Mobile Cards -->
				<template v-else-if="rows.length && activeReport === 'Case Diary'">
					<div class="space-y-2.5">
						<div
							v-for="(rowObj, idx) in normalizedRows"
							:key="idx"
							class="bg-white rounded-xl border border-gray-200 p-3.5 shadow-sm active:scale-[0.99] transition cursor-pointer"
							@click="rowObj.case_id && openDoc('Case', rowObj.case_id)"
						>
							<div class="flex items-start justify-between gap-2">
								<div class="min-w-0">
									<div class="text-sm font-semibold text-gray-900">
										{{ splitLines(rowObj.case_title)[0] || rowObj.case_id || "Case" }}
									</div>
									<div class="text-xs text-gray-500 mt-0.5">
										{{ rowObj.case_id }}
										<span v-if="splitLines(rowObj.case_title)[1]">
											· {{ splitLines(rowObj.case_title)[1] }}
										</span>
									</div>
								</div>
								<Badge v-if="rowObj.hearing_date" theme="blue" variant="subtle" size="sm">
									{{ formatDate(rowObj.hearing_date) }}
								</Badge>
							</div>

							<div class="mt-2.5 grid grid-cols-1 sm:grid-cols-2 gap-1 text-xs text-gray-600">
								<div v-if="rowObj.court_number_and_judge">
									<span class="font-medium text-gray-500">Court/Judge:</span>
									{{ rowObj.court_number_and_judge }}
								</div>
								<div v-if="rowObj.case_stage">
									<span class="font-medium text-gray-500">Stage:</span>
									{{ rowObj.case_stage }}
								</div>
								<div v-if="rowObj.purpose_of_hearing">
									<span class="font-medium text-gray-500">Next Purpose:</span>
									{{ rowObj.purpose_of_hearing }}
								</div>
								<div v-if="rowObj.next_hearing_date">
									<span class="font-medium text-gray-500">Next Hearing:</span>
									{{ formatDate(rowObj.next_hearing_date) }}
								</div>
								<div v-if="rowObj.business_on_date">
									<span class="font-medium text-gray-500">Previous Date:</span>
									{{ formatDate(rowObj.business_on_date) }}
								</div>
								<div v-if="rowObj.assigned_to">
									<span class="font-medium text-gray-500">Assigned To:</span>
									{{ rowObj.assigned_to }}
								</div>
							</div>
						</div>
					</div>
				</template>

				<!-- Generic Report Table -->
				<div
					v-else-if="rows.length"
					class="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm"
				>
					<div class="overflow-x-auto">
						<table class="min-w-full divide-y divide-gray-200 text-xs">
							<thead class="bg-gray-50">
								<tr>
									<th
										v-for="col in columns"
										:key="col.fieldname"
										class="px-3 py-2.5 text-left font-semibold text-gray-600 whitespace-nowrap"
									>
										{{ col.label || col.fieldname }}
									</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-100">
								<tr v-for="(rowObj, rIdx) in normalizedRows" :key="rIdx" class="hover:bg-gray-50">
									<td
										v-for="col in columns"
										:key="col.fieldname"
										class="px-3 py-2.5 text-gray-800 whitespace-nowrap"
									>
										<button
											v-if="col.fieldtype === 'Link' && col.options && rowObj[col.fieldname]"
											type="button"
											class="text-blue-600 font-medium hover:underline"
											@click="openDoc(col.options, String(rowObj[col.fieldname]))"
										>
											{{ rowObj[col.fieldname] }}
										</button>
										<span v-else>{{ formatDisplayValue(rowObj[col.fieldname], col.fieldtype) || "—" }}</span>
									</td>
								</tr>
							</tbody>
						</table>
					</div>
				</div>

				<EmptyState
					v-else
					icon="bar-chart-2"
					:message="`No data returned for ${activeReport}`"
				/>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from "vue"
import { useRoute, useRouter } from "vue-router"
import { call } from "@/utils/frappe"
import BaseLayout from "@/components/BaseLayout.vue"
import LinkField from "@/components/LinkField.vue"
import EmptyState from "@/components/EmptyState.vue"
import { formatDate, formatDisplayValue } from "@/utils/format"

const route = useRoute()
const router = useRouter()

const reports = [
	"Case Diary",
	"Case Central Metrics",
	"Court Matters without Case",
	"Matter Analytics",
]

const activeReport = ref(String(route.query.report || "Case Diary"))
const filterDefs = ref([])
const filterValues = reactive({})
const columns = ref([])
const rows = ref([])
const loading = ref(false)
const errorMessage = ref("")

const normalizedRows = computed(() =>
	rows.value.map((r) => {
		if (Array.isArray(r)) {
			const obj = {}
			columns.value.forEach((c, idx) => {
				obj[c.fieldname] = r[idx]
			})
			return obj
		}
		return r || {}
	})
)

function splitLines(val) {
	return String(val || "")
		.split("\n")
		.filter(Boolean)
}

async function loadMetaAndRun() {
	errorMessage.value = ""
	for (const k of Object.keys(filterValues)) delete filterValues[k]
	try {
		const meta = await call("casecentral.pwa.get_pwa_report_meta", {
			report_name: activeReport.value,
		})
		filterDefs.value = meta?.filters || []
		for (const f of filterDefs.value) {
			filterValues[f.fieldname] = f.default ?? ""
		}
	} catch (err) {
		filterDefs.value = []
		errorMessage.value = err?.message || "Unable to load report filters"
		return
	}
	await runReport()
}

async function runReport() {
	loading.value = true
	errorMessage.value = ""
	try {
		const payload = {}
		for (const [k, v] of Object.entries(filterValues)) {
			if (v !== "" && v != null) payload[k] = v
		}
		const res = await call("casecentral.pwa.run_pwa_report", {
			report_name: activeReport.value,
			filters: JSON.stringify(payload),
		})
		columns.value = res?.columns || []
		rows.value = res?.result || []
	} catch (err) {
		columns.value = []
		rows.value = []
		errorMessage.value = err?.message || `Failed to run ${activeReport.value}`
	} finally {
		loading.value = false
	}
}

function selectReport(name) {
	activeReport.value = name
	loadMetaAndRun()
}

async function refreshReport(done) {
	await runReport()
	if (typeof done === "function") done()
}

function openDoc(doctype, name) {
	router.push({ name: "DocFormEdit", params: { doctype, name } })
}

watch(
	() => route.query.report,
	(val) => {
		if (val && reports.includes(String(val)) && activeReport.value !== String(val)) {
			activeReport.value = String(val)
			loadMetaAndRun()
		}
	}
)

onMounted(loadMetaAndRun)
</script>
