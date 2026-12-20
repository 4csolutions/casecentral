<template>
	<BaseLayout pageTitle="All Features">
		<template #body>
			<div class="p-4 space-y-5">
				<div>
					<div class="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-2">
						Dashboard & Tools
					</div>
					<div class="space-y-2.5">
						<button
							type="button"
							class="w-full bg-white rounded-xl border border-gray-200 p-3.5 flex items-center justify-between text-left shadow-sm active:scale-[0.99] transition"
							@click="router.push({ name: 'Dashboard' })"
						>
							<div class="flex items-center gap-3">
								<FeatherIcon name="bar-chart-2" class="h-5 w-5 text-blue-600 shrink-0" />
								<div>
									<div class="text-sm font-semibold text-gray-900">Case Central Dashboard</div>
									<div class="text-xs text-gray-500">KPIs, summary charts & upcoming hearings</div>
								</div>
							</div>
							<FeatherIcon name="chevron-right" class="h-4 w-4 text-gray-400 shrink-0" />
						</button>
						<div class="grid grid-cols-2 gap-2.5">
							<button
								type="button"
								class="bg-white rounded-xl border border-gray-200 p-3.5 flex items-center gap-3 text-left shadow-sm active:scale-[0.98] transition"
								@click="router.push({ name: 'Scanner' })"
							>
								<FeatherIcon name="maximize" class="h-5 w-5 text-gray-700 shrink-0" />
								<span class="text-sm font-medium text-gray-900">File Scanner</span>
							</button>
							<button
								type="button"
								class="bg-white rounded-xl border border-gray-200 p-3.5 flex items-center gap-3 text-left shadow-sm active:scale-[0.98] transition"
								@click="router.push({ name: 'GenerateDocx' })"
							>
								<FeatherIcon name="file-text" class="h-5 w-5 text-gray-700 shrink-0" />
								<span class="text-sm font-medium text-gray-900">Generate .docx</span>
							</button>
						</div>
					</div>
				</div>

				<div v-for="mod in visibleModules" :key="mod.id">
					<div class="text-xs font-semibold uppercase tracking-wide text-gray-500 mb-2">
						{{ mod.title }}
					</div>
					<div class="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100 shadow-sm">
						<button
							v-for="dt in mod.doctypes"
							:key="dt.doctype"
							type="button"
							class="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-gray-50"
							@click="router.push({ name: 'DoctypeList', params: { doctype: dt.doctype } })"
						>
							<span class="text-sm font-medium text-gray-900">{{ dt.label }}</span>
							<FeatherIcon name="chevron-right" class="h-4 w-4 text-gray-400" />
						</button>
					</div>
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { computed, inject } from "vue"
import { useRouter } from "vue-router"
import BaseLayout from "@/components/BaseLayout.vue"

const router = useRouter()
const boot = inject("$boot")

const visibleModules = computed(() =>
	(boot?.data?.modules || []).filter((m) => m.doctypes && m.doctypes.length)
)
</script>
