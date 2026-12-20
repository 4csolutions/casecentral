<template>
	<div ref="rootEl" class="relative">
		<div class="relative flex items-center">
			<input
				type="text"
				:value="modelValue"
				:disabled="disabled"
				:placeholder="placeholder || `Select ${doctype}...`"
				autocomplete="off"
				class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 pr-8 text-sm text-gray-900 placeholder-gray-400 focus:border-gray-900 focus:outline-none disabled:bg-gray-100 disabled:text-gray-600"
				@focus="onFocus"
				@input="onInput"
			/>
			<button
				v-if="modelValue && !disabled"
				type="button"
				class="absolute right-7 p-1 text-gray-400 hover:text-gray-700"
				aria-label="Clear"
				@click.stop="clearValue"
			>
				<FeatherIcon name="x" class="h-3.5 w-3.5" />
			</button>
			<button
				type="button"
				:disabled="disabled"
				class="absolute right-2 p-1 text-gray-500 hover:text-gray-900 disabled:opacity-40"
				aria-label="Show options"
				@click.stop="toggleDropdown"
			>
				<FeatherIcon name="chevron-down" class="h-4 w-4" />
			</button>
		</div>

		<div
			v-if="open"
			class="absolute z-50 mt-1 max-h-56 w-full overflow-y-auto rounded-lg border border-gray-200 bg-white shadow-lg"
		>
			<div v-if="loading" class="px-3 py-2 text-xs text-gray-500">
				Loading...
			</div>
			<div v-else-if="!options.length" class="px-3 py-2 text-xs text-gray-500">
				No matching records
			</div>
			<button
				v-for="opt in options"
				:key="opt.value"
				type="button"
				class="w-full px-3 py-2 text-left text-sm hover:bg-gray-50 border-b border-gray-100 last:border-0"
				@mousedown.prevent="selectOption(opt)"
			>
				<div class="font-medium text-gray-900 truncate">{{ opt.value }}</div>
				<div
					v-if="opt.label && opt.label !== opt.value"
					class="text-xs text-gray-500 truncate"
				>
					{{ opt.label }}
				</div>
			</button>
		</div>
	</div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue"
import { call } from "@/utils/frappe"

const props = defineProps({
	modelValue: { type: String, default: "" },
	doctype: { type: String, required: true },
	filters: { type: Object, default: null },
	customMethod: { type: String, default: "" },
	customArgs: { type: Object, default: null },
	disabled: { type: Boolean, default: false },
	placeholder: { type: String, default: "" },
})

const emit = defineEmits(["update:modelValue", "change"])

const rootEl = ref(null)
const open = ref(false)
const loading = ref(false)
const options = ref([])
let debounceTimer = null

async function fetchOptions(txt) {
	if (props.disabled) return
	loading.value = true
	open.value = true
	try {
		if (props.customMethod) {
			const res = await call(props.customMethod, {
				...(props.customArgs || {}),
				txt: txt || "",
			})
			options.value = Array.isArray(res) ? res : []
		} else {
			const args = { doctype: props.doctype, txt: txt || "" }
			if (props.filters) args.filters = JSON.stringify(props.filters)
			const res = await call("casecentral.pwa.search_link_options", args)
			options.value = Array.isArray(res) ? res : []
		}
	} catch (_) {
		options.value = []
	} finally {
		loading.value = false
	}
}

function onFocus() {
	fetchOptions(props.modelValue)
}

function onInput(e) {
	const val = e.target.value
	emit("update:modelValue", val)
	clearTimeout(debounceTimer)
	debounceTimer = setTimeout(() => fetchOptions(val), 220)
}

function toggleDropdown() {
	if (open.value) {
		open.value = false
	} else {
		fetchOptions("")
	}
}

function selectOption(opt) {
	emit("update:modelValue", opt.value)
	emit("change", opt.value)
	open.value = false
}

function clearValue() {
	emit("update:modelValue", "")
	emit("change", "")
	open.value = false
}

function handleOutsideClick(e) {
	if (rootEl.value && !rootEl.value.contains(e.target)) {
		open.value = false
	}
}

onMounted(() => document.addEventListener("click", handleOutsideClick))
onBeforeUnmount(() => document.removeEventListener("click", handleOutsideClick))
</script>
