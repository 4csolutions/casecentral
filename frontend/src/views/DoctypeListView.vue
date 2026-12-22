<template>
	<BaseLayout
		:pageTitle="pageLabel"
		:showBack="!fixedDoctype"
		:refreshable="true"
		@refresh="refreshList"
	>
		<template #header-actions>
			<Button
				v-if="canCreate"
				variant="solid"
				size="sm"
				@click="openNew"
			>
				<template #prefix>
					<FeatherIcon name="plus" class="h-3.5 w-3.5" />
				</template>
				New
			</Button>
		</template>

		<template #body>
			<div class="p-4 space-y-3">
				<!-- Single DocType -->
				<div
					v-if="isSingle"
					class="bg-white rounded-xl border border-gray-200 p-5 text-center space-y-3"
				>
					<div class="text-base font-semibold text-gray-900">{{ pageLabel }}</div>
					<p class="text-xs text-gray-500">Tap below to edit settings.</p>
					<Button variant="solid" @click="openDoc(doctype)">Edit Settings</Button>
				</div>

				<template v-else>
					<!-- Search & Toolbar -->
					<div class="flex items-center gap-2">
						<div class="relative flex-1 flex items-center">
							<FeatherIcon
								name="search"
								class="h-4 w-4 text-gray-400 absolute left-3 pointer-events-none"
							/>
							<input
								v-model="searchQuery"
								type="search"
								:placeholder="`Search ${pageLabel}...`"
								class="w-full rounded-xl border border-gray-200 bg-white pl-9 pr-3 py-2 text-sm text-gray-900 focus:border-gray-900 focus:outline-none"
								@input="debouncedFetch"
							/>
						</div>
						<Button
							v-if="filterMeta.length"
							:variant="activeFilterCount ? 'solid' : 'outline'"
							size="md"
							class="shrink-0 bg-white"
							@click="filtersOpen = !filtersOpen"
						>
							<FeatherIcon name="sliders" class="h-4 w-4" />
							<span v-if="activeFilterCount" class="ml-1 text-xs">{{ activeFilterCount }}</span>
						</Button>
						<Button
							v-if="hasCalendar"
							variant="outline"
							size="md"
							class="shrink-0 bg-white"
							@click="toggleCalendar"
						>
							<FeatherIcon name="calendar" class="h-4 w-4" />
						</Button>
						<Button
							v-if="doctype === 'Legal Templates'"
							variant="outline"
							size="md"
							class="shrink-0 bg-white"
							@click="router.push({ name: 'GenerateDocx' })"
						>
							<FeatherIcon name="file-text" class="h-4 w-4" />
						</Button>
					</div>

					<!-- Filter Panel -->
					<div
						v-if="filtersOpen && filterMeta.length"
						class="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3 shadow-sm"
					>
						<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
							<div v-for="f in filterMeta" :key="f.fieldname">
								<label class="block text-xs font-medium text-gray-600 mb-1">
									{{ f.label }}
								</label>
								<select
									v-if="f.fieldtype === 'Select'"
									v-model="activeFilters[f.fieldname]"
									class="w-full rounded-lg border border-gray-300 bg-white px-2.5 py-2 text-sm text-gray-900"
									@change="fetchRecords"
								>
									<option
										v-for="(opt, idx) in f.options || []"
										:key="idx"
										:value="typeof opt === 'object' ? opt.value : opt"
									>
										{{ typeof opt === "object" ? opt.label : opt || `All ${f.label}` }}
									</option>
								</select>
								<LinkField
									v-else-if="f.fieldtype === 'Link' && f.options"
									v-model="activeFilters[f.fieldname]"
									:doctype="f.options"
									:placeholder="`Filter by ${f.label}...`"
									@change="fetchRecords"
								/>
								<input
									v-else
									v-model="activeFilters[f.fieldname]"
									:type="f.fieldtype === 'Date' ? 'date' : 'text'"
									:placeholder="`Filter by ${f.label}...`"
									class="w-full rounded-lg border border-gray-300 bg-white px-2.5 py-2 text-sm text-gray-900"
									@change="fetchRecords"
								/>
							</div>
						</div>
						<div v-if="activeFilterCount" class="flex justify-end">
							<Button variant="subtle" theme="red" size="sm" @click="clearFilters">
								Clear Filters
							</Button>
						</div>
					</div>

					<!-- Calendar Panel (Next 30 Days) -->
					<div
						v-if="calendarOpen"
						class="bg-white rounded-xl border border-gray-200 p-3.5 space-y-2 shadow-sm"
					>
						<div class="flex items-center justify-between">
							<span class="text-xs font-semibold text-gray-700">
								Upcoming {{ pageLabel }} (Next 30 Days)
							</span>
							<button
								type="button"
								class="text-xs text-gray-500 hover:text-gray-900"
								@click="calendarOpen = false"
							>
								Close
							</button>
						</div>
						<div v-if="calendarLoading" class="text-xs text-gray-500 py-2">
							Loading calendar events...
						</div>
						<div v-else-if="!calendarEvents.length" class="text-xs text-gray-500 py-2">
							No upcoming events in the next 30 days.
						</div>
						<div v-else class="divide-y divide-gray-100">
							<button
								v-for="ev in calendarEvents"
								:key="ev.name"
								type="button"
								class="w-full py-2.5 flex items-center justify-between gap-2 text-left hover:bg-gray-50"
								@click="openDoc(ev.name)"
							>
								<div class="min-w-0">
									<div class="text-sm font-medium text-gray-900 truncate">
										{{ (ev.title || ev.name || "").replace(/\r/g, " — ") }}
									</div>
									<div class="text-xs text-gray-500">
										{{ formatDate(ev.next_hearing_date || ev.appointment_datetime || ev.start) }}
									</div>
								</div>
								<StatusBadge :status="ev.status" :doctype="doctype" />
							</button>
						</div>
					</div>

					<!-- Records List -->
					<div v-if="loading && !records.length" class="space-y-2.5">
						<div
							v-for="n in 4"
							:key="n"
							class="h-20 rounded-xl bg-white border border-gray-200 animate-pulse"
						/>
					</div>

					<div v-else-if="errorMessage" class="rounded-xl bg-red-50 border border-red-200 p-4 text-sm text-red-700">
						{{ errorMessage }}
					</div>

					<div v-else-if="records.length" class="space-y-2.5">
						<div
							v-for="row in records"
							:key="row.name"
							class="bg-white rounded-xl border border-gray-200 p-3.5 shadow-sm active:scale-[0.99] transition cursor-pointer"
							@click="openDoc(row.name)"
						>
							<div class="flex items-start justify-between gap-2">
								<div class="min-w-0">
									<div class="text-sm font-semibold text-gray-900 truncate">
										{{ row[titleField] || row.name }}
									</div>
									<div class="text-xs text-gray-500 truncate mt-0.5">
										{{ row.name }}
									</div>
								</div>
								<StatusBadge :status="getRowStatus(row)" :doctype="doctype" />
							</div>

							<div
								v-if="metaFields(row).length"
								class="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-gray-600"
							>
								<span v-for="m in metaFields(row)" :key="m.label">
									<span class="font-medium text-gray-500">{{ m.label }}:</span>
									{{ m.value }}
								</span>
							</div>

							<div
								v-if="doctype === 'Legal Templates' && row.template_file"
								class="mt-2.5 pt-2 border-t border-gray-100 flex gap-2"
								@click.stop
							>
								<Button
									variant="subtle"
									size="sm"
									@click="router.push({ name: 'GenerateDocx', query: { template: row.name } })"
								>
									Generate .docx
								</Button>
							</div>
						</div>
					</div>

					<EmptyState
						v-else
						:message="`No ${pageLabel} records found`"
						description="Try clearing filters or create a new record."
					/>
				</template>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { ref, reactive, computed, watch, inject, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { call } from "@/utils/frappe"
import BaseLayout from "@/components/BaseLayout.vue"
import StatusBadge from "@/components/StatusBadge.vue"
import LinkField from "@/components/LinkField.vue"
import EmptyState from "@/components/EmptyState.vue"
import { formatDate, formatDisplayValue } from "@/utils/format"

const props = defineProps({
	fixedDoctype: { type: String, default: "" },
})

const route = useRoute()
const router = useRouter()
const boot = inject("$boot")

const doctype = computed(() => props.fixedDoctype || String(route.params.doctype || ""))
const pageLabel = computed(() => {
	for (const m of boot?.data?.modules || []) {
		const hit = (m.doctypes || []).find((d) => d.doctype === doctype.value)
		if (hit) return hit.label
	}
	return doctype.value
})

const records = ref([])
const columns = ref([])
const filterMeta = ref([])
const titleField = ref("name")
const isSingle = ref(false)
const canCreate = ref(false)
const loading = ref(false)
const errorMessage = ref("")

const searchQuery = ref("")
const filtersOpen = ref(false)
const activeFilters = reactive({})

const calendarOpen = ref(false)
const calendarLoading = ref(false)
const calendarEvents = ref([])

const hasCalendar = computed(
	() => doctype.value === "Case" || doctype.value === "Customer Appointment"
)

const activeFilterCount = computed(
	() => Object.values(activeFilters).filter((v) => v !== "" && v != null).length
)

let debounceTimer = null

function debouncedFetch() {
	clearTimeout(debounceTimer)
	debounceTimer = setTimeout(fetchRecords, 280)
}

async function fetchRecords() {
	if (!doctype.value) return
	loading.value = true
	errorMessage.value = ""
	try {
		const cleanFilters = {}
		for (const [k, v] of Object.entries(activeFilters)) {
			if (v !== "" && v != null) cleanFilters[k] = v
		}
		const res = await call("casecentral.pwa.get_doctype_records", {
			doctype: doctype.value,
			search: searchQuery.value.trim(),
			filters: JSON.stringify(cleanFilters),
			limit: 50,
		})
		isSingle.value = Boolean(res?.is_single)
		records.value = res?.records || []
		columns.value = res?.columns || []
		filterMeta.value = res?.filter_meta || []
		titleField.value = res?.title_field || "name"
		canCreate.value = Boolean(res?.can_create)
	} catch (err) {
		errorMessage.value = err?.message || `Unable to load ${doctype.value}`
	} finally {
		loading.value = false
	}
}

async function refreshList(done) {
	await fetchRecords()
	if (typeof done === "function") done()
}

function clearFilters() {
	for (const k of Object.keys(activeFilters)) delete activeFilters[k]
	fetchRecords()
}

async function toggleCalendar() {
	calendarOpen.value = !calendarOpen.value
	if (!calendarOpen.value) return
	calendarLoading.value = true
	try {
		const now = new Date()
		const start = now.toISOString().slice(0, 10)
		const end = new Date(now.getTime() + 30 * 86400000).toISOString().slice(0, 10)
		const res = await call("casecentral.pwa.get_pwa_calendar_events", {
			doctype: doctype.value,
			start,
			end,
		})
		calendarEvents.value = Array.isArray(res) ? res : []
	} catch (_) {
		calendarEvents.value = []
	} finally {
		calendarLoading.value = false
	}
}

function getRowStatus(row) {
	if (doctype.value === "Legal Templates") {
		if (row.related_doctype) return "DocType Created"
		if (row.template_file) return "Template Uploaded"
		return "Draft / No File"
	}
	if (doctype.value === "File Movement" && row.docstatus === 2) return "Cancelled"
	return row.status || ""
}

function metaFields(row) {
	return columns.value
		.filter((c) => c.fieldname !== titleField.value && c.fieldname !== "status")
		.slice(0, 3)
		.map((c) => ({ label: c.label, value: formatDisplayValue(row[c.fieldname], c.fieldtype) }))
		.filter((m) => m.value !== undefined && m.value !== null && m.value !== "")
}

function openDoc(name) {
	router.push({ name: "DocFormEdit", params: { doctype: doctype.value, name } })
}

function openNew() {
	router.push({ name: "DocFormNew", params: { doctype: doctype.value } })
}

watch(doctype, () => {
	searchQuery.value = ""
	filtersOpen.value = false
	calendarOpen.value = false
	for (const k of Object.keys(activeFilters)) delete activeFilters[k]
	fetchRecords()
})

onMounted(fetchRecords)
</script>
