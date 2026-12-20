<template>
	<BaseLayout pageTitle="Generate Document (.docx)" :showBack="true">
		<template #body>
			<div class="p-4">
				<div v-if="loading" class="bg-white rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-500">
					Loading templates...
				</div>

				<EmptyState
					v-else-if="!templates.length"
					icon="file-text"
					message="No Legal Templates with a .docx file found"
				/>

				<div v-else class="bg-white rounded-xl border border-gray-200 p-4 space-y-4 shadow-sm">
					<div>
						<label class="block text-xs font-medium text-gray-600 mb-1">
							Legal Template
						</label>
						<select
							v-model="selectedTemplate"
							class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900"
							@change="onTemplateChange"
						>
							<option v-for="t in templates" :key="t.name" :value="t.name">
								{{ t.template_name || t.name }}
							</option>
						</select>
					</div>

					<div>
						<label class="block text-xs font-medium text-gray-600 mb-1">
							DocType
						</label>
						<select
							v-model="selectedDoctype"
							class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900"
							@change="selectedRecord = ''"
						>
							<option v-for="dt in doctypes" :key="dt" :value="dt">
								{{ dt }}
							</option>
						</select>
					</div>

					<div>
						<label class="block text-xs font-medium text-gray-600 mb-1">
							Record ({{ selectedDoctype }})
						</label>
						<LinkField
							v-model="selectedRecord"
							:doctype="selectedDoctype"
							:placeholder="`Select a ${selectedDoctype} record...`"
						/>
					</div>

					<div class="flex items-center justify-between gap-2 pt-2">
						<Button
							variant="outline"
							@click="router.push({ name: 'DocFormNew', params: { doctype: selectedDoctype } })"
						>
							+ New {{ selectedDoctype }}
						</Button>
						<Button variant="solid" @click="downloadDocx">
							Download .docx
						</Button>
					</div>
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { ref, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { call, toast } from "@/utils/frappe"
import BaseLayout from "@/components/BaseLayout.vue"
import LinkField from "@/components/LinkField.vue"
import EmptyState from "@/components/EmptyState.vue"

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const templates = ref([])
const doctypes = ref([])
const selectedTemplate = ref("")
const selectedDoctype = ref("")
const selectedRecord = ref("")

function onTemplateChange() {
	const t = templates.value.find((x) => x.name === selectedTemplate.value)
	if (t?.related_doctype && doctypes.value.includes(t.related_doctype)) {
		selectedDoctype.value = t.related_doctype
		selectedRecord.value = ""
	}
}

function downloadDocx() {
	if (!selectedTemplate.value || !selectedDoctype.value || !selectedRecord.value.trim()) {
		toast.error("Please select a Template, DocType, and Record")
		return
	}
	const url =
		`/api/method/casecentral.legal_documents.doctype.legal_templates.legal_templates.generate_document` +
		`?doctype=${encodeURIComponent(selectedDoctype.value)}` +
		`&docname=${encodeURIComponent(selectedRecord.value.trim())}` +
		`&legal_template_name=${encodeURIComponent(selectedTemplate.value)}`
	window.open(url, "_blank", "noopener")
}

onMounted(async () => {
	try {
		const res = await call("casecentral.pwa.get_generate_docx_options")
		templates.value = res?.templates || []
		doctypes.value = res?.doctypes || []
		const pre = String(route.query.template || "")
		const initial = templates.value.find((t) => t.name === pre) || templates.value[0]
		if (initial) {
			selectedTemplate.value = initial.name
			selectedDoctype.value =
				initial.related_doctype && doctypes.value.includes(initial.related_doctype)
					? initial.related_doctype
					: doctypes.value[0] || ""
		}
	} finally {
		loading.value = false
	}
})
</script>
