<template>
	<ion-modal
		ref="modalRef"
		class="cc-sheet-modal"
		:is-open="isOpen"
		:initial-breakpoint="0.85"
		:breakpoints="[0, 0.65, 0.85, 0.95]"
		@didDismiss="close"
	>
		<ion-header class="ion-no-border">
			<div class="bg-white border-b border-gray-200 px-4 pt-5 pb-3 flex items-center justify-between gap-2">
				<div class="min-w-0">
					<h2 class="text-base font-bold text-gray-900 truncate">Send a Raven</h2>
					<p class="text-xs text-gray-500 truncate">
						{{ doctype }}: {{ docName }}
					</p>
				</div>
				<div class="flex items-center gap-2 shrink-0">
					<Button
						variant="solid"
						size="sm"
						:loading="sending"
						:disabled="!selectedChannel || sending"
						@click="send"
					>
						<template #prefix>
							<FeatherIcon name="send" class="h-3.5 w-3.5" />
						</template>
						Send
					</Button>
					<button
						type="button"
						class="p-1.5 rounded-lg text-gray-500 hover:bg-gray-100"
						aria-label="Close"
						@click="close"
					>
						<FeatherIcon name="x" class="h-5 w-5" />
					</button>
				</div>
			</div>
		</ion-header>

		<ion-content class="ion-padding" style="--background: #f4f5f6;">
			<div class="space-y-4 pb-16">
				<div v-if="loading" class="bg-white rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-500">
					Loading channels...
				</div>

				<div v-else-if="!channels.length" class="bg-white rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-500">
					No Raven channels found.
				</div>

				<template v-else>
					<!-- Channel / Person Picker -->
					<div class="bg-white rounded-xl border border-gray-200 p-3.5 space-y-2.5 shadow-sm">
						<label class="block text-xs font-semibold text-gray-700">
							Channel or Person <span class="text-red-500">*</span>
						</label>
						<div class="relative flex items-center">
							<FeatherIcon
								name="search"
								class="h-4 w-4 text-gray-400 absolute left-3 pointer-events-none"
							/>
							<input
								v-model="channelQuery"
								type="search"
								placeholder="Search channel or person..."
								class="w-full rounded-lg border border-gray-300 bg-white pl-9 pr-3 py-2 text-sm text-gray-900 focus:border-gray-900 focus:outline-none"
							/>
						</div>

						<div class="max-h-40 overflow-y-auto divide-y divide-gray-100 rounded-lg border border-gray-200">
							<button
								v-for="ch in filteredChannels"
								:key="ch.name"
								type="button"
								class="w-full px-3 py-2.5 flex items-center justify-between gap-2 text-left transition"
								:class="selectedChannel === ch.name ? 'bg-blue-50' : 'hover:bg-gray-50'"
								@click="selectedChannel = ch.name"
							>
								<div class="min-w-0">
									<div class="text-sm font-medium text-gray-900 truncate flex items-center gap-1.5">
										<FeatherIcon
											:name="ch.is_direct_message ? 'user' : 'hash'"
											class="h-3.5 w-3.5 text-gray-400 shrink-0"
										/>
										<span class="truncate">{{ ch.label }}</span>
									</div>
									<div v-if="ch.description" class="text-[11px] text-gray-500 truncate pl-5">
										{{ ch.description }}
									</div>
								</div>
								<FeatherIcon
									v-if="selectedChannel === ch.name"
									name="check"
									class="h-4 w-4 text-blue-600 shrink-0"
								/>
							</button>
							<div v-if="!filteredChannels.length" class="p-3 text-xs text-gray-500 text-center">
								No matching channels
							</div>
						</div>
					</div>

					<!-- Message -->
					<div class="bg-white rounded-xl border border-gray-200 p-3.5 space-y-2 shadow-sm">
						<label class="block text-xs font-semibold text-gray-700">
							Message
						</label>
						<textarea
							v-model="messageText"
							rows="3"
							placeholder="Add an optional note to send with this document..."
							class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 focus:border-gray-900 focus:outline-none"
						/>
					</div>

					<!-- Optional Attachment -->
					<div
						v-if="attachments.length"
						class="bg-white rounded-xl border border-gray-200 p-3.5 space-y-2 shadow-sm"
					>
						<div class="flex items-center justify-between">
							<label class="text-xs font-semibold text-gray-700">
								Attach Document File (Optional)
							</label>
							<button
								v-if="selectedFileUrl"
								type="button"
								class="text-xs text-gray-500 hover:text-gray-900"
								@click="selectedFileUrl = ''"
							>
								Clear
							</button>
						</div>
						<div class="space-y-1.5 max-h-32 overflow-y-auto">
							<label
								v-for="file in attachments"
								:key="file.name"
								class="flex items-center gap-2 text-xs text-gray-800 py-1 cursor-pointer"
							>
								<input
									v-model="selectedFileUrl"
									type="radio"
									name="raven-pwa-attachment"
									:value="file.file_url"
								/>
								<span class="truncate">{{ file.file_name || file.file_url }}</span>
							</label>
						</div>
					</div>

					<!-- Bottom Send CTA -->
					<div class="pt-1">
						<Button
							variant="solid"
							size="lg"
							class="w-full"
							:loading="sending"
							:disabled="!selectedChannel || sending"
							@click="send"
						>
							<template #prefix>
								<FeatherIcon name="send" class="h-4 w-4" />
							</template>
							Send Raven
						</Button>
					</div>
				</template>
			</div>
		</ion-content>
	</ion-modal>
</template>

<script setup>
import { ref, computed, watch, onMounted } from "vue"
import { IonModal, IonHeader, IonContent } from "@ionic/vue"
import { call, toast } from "@/utils/frappe"
import { getCachedRavenChannels, getPeekRavenChannels } from "@/data/bootstrap"

const props = defineProps({
	isOpen: { type: Boolean, default: false },
	doctype: { type: String, required: true },
	docName: { type: String, required: true },
})

const emit = defineEmits(["close", "sent"])

const modalRef = ref(null)
const loading = ref(false)
const sending = ref(false)
const channels = ref(getPeekRavenChannels() || [])
const attachments = ref([])
const channelQuery = ref("")
const selectedChannel = ref("")
const messageText = ref("")
const selectedFileUrl = ref("")

const filteredChannels = computed(() => {
	const q = channelQuery.value.trim().toLowerCase()
	if (!q) return channels.value
	return channels.value.filter(
		(ch) =>
			String(ch.label || "").toLowerCase().includes(q) ||
			String(ch.description || "").toLowerCase().includes(q)
	)
})

async function loadData() {
	channelQuery.value = ""
	selectedChannel.value = ""
	messageText.value = ""
	selectedFileUrl.value = ""
	attachments.value = []

	const cached = getPeekRavenChannels()
	if (cached) {
		channels.value = cached
		loading.value = false
	} else {
		loading.value = true
	}

	// Load attachments independently without blocking channel picker
	call("casecentral.pwa.get_doc_attachments", {
		doctype: props.doctype,
		name: props.docName,
	})
		.then((res) => {
			attachments.value = Array.isArray(res) ? res : []
		})
		.catch(() => {
			attachments.value = []
		})

	if (cached) return

	try {
		channels.value = await getCachedRavenChannels()
	} catch (err) {
		channels.value = []
		toast.error(err?.message || "Unable to load Raven channels")
	} finally {
		loading.value = false
	}
}

// Prefetch channels in background when form opens so the modal renders instantly
onMounted(() => {
	if (!getPeekRavenChannels()) {
		getCachedRavenChannels().catch(() => {})
	}
})

async function send() {
	if (!selectedChannel.value) {
		toast.error("Please select a channel or person")
		return
	}
	sending.value = true
	try {
		await call("casecentral.pwa.send_raven_from_pwa", {
			doctype: props.doctype,
			name: props.docName,
			channel_id: selectedChannel.value,
			message: messageText.value,
			file_url: selectedFileUrl.value,
		})
		toast.success("Raven sent!")
		emit("sent")
		close()
	} catch (err) {
		toast.error(err?.message || "Failed to send Raven")
	} finally {
		sending.value = false
	}
}

function close() {
	modalRef.value?.$el?.dismiss?.()
	emit("close")
}

watch(
	() => props.isOpen,
	(open) => {
		if (open) loadData()
	}
)
</script>
