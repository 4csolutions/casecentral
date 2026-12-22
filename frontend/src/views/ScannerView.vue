<template>
	<BaseLayout pageTitle="File Movement Scanner" :showBack="true">
		<template #body>
			<div class="p-4 space-y-4">
				<div class="bg-white rounded-xl border border-gray-200 p-4 space-y-3 shadow-sm">
					<div class="flex items-center justify-between">
						<span class="text-sm font-semibold text-gray-900">
							Scan or Lookup Matter / Case
						</span>
						<Button
							v-if="hasBarcodeDetector"
							:variant="cameraActive ? 'subtle' : 'solid'"
							:theme="cameraActive ? 'red' : 'gray'"
							size="sm"
							@click="cameraActive ? stopCamera() : startCamera()"
						>
							{{ cameraActive ? "Stop Camera" : "Open Camera" }}
						</Button>
					</div>

					<div
						v-show="cameraActive"
						class="relative rounded-xl overflow-hidden bg-black aspect-video"
					>
						<video
							ref="videoEl"
							playsinline
							autoplay
							muted
							class="w-full h-full object-cover"
						/>
						<div class="absolute inset-0 flex items-center justify-center pointer-events-none">
							<div class="w-3/4 h-24 border-2 border-blue-400 rounded-lg" />
						</div>
					</div>

					<form class="flex gap-2" @submit.prevent="lookup()">
						<input
							v-model="code"
							type="text"
							placeholder="Scan or enter Case / Matter ID or Barcode..."
							class="flex-1 rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 focus:border-gray-900 focus:outline-none"
						/>
						<Button type="submit" variant="solid" :loading="loading">Lookup</Button>
					</form>

					<div
						v-if="errorMessage"
						class="rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-800"
					>
						{{ errorMessage }}
					</div>

					<div
						v-if="result"
						class="rounded-xl border border-gray-200 p-3.5 flex items-center justify-between gap-3"
					>
						<div class="min-w-0">
							<div class="text-[11px] uppercase font-semibold text-gray-400">
								{{ result.type }}
							</div>
							<div class="text-sm font-bold text-gray-900 truncate">
								{{ result.case_name || result.matter || code }}
							</div>
							<div v-if="result.matter" class="text-xs text-gray-500">
								Matter: {{ result.matter }}
							</div>
							<div v-if="result.taken_away" class="mt-1">
								<StatusBadge status="Taken Away" doctype="File Movement" />
							</div>
						</div>
						<Button variant="solid" size="sm" @click="openResult">Open</Button>
					</div>
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { ref, onBeforeUnmount } from "vue"
import { useRouter } from "vue-router"
import { call, toast } from "@/utils/frappe"
import BaseLayout from "@/components/BaseLayout.vue"
import StatusBadge from "@/components/StatusBadge.vue"

const router = useRouter()

const code = ref("")
const loading = ref(false)
const result = ref(null)
const errorMessage = ref("")
const cameraActive = ref(false)
const videoEl = ref(null)

const hasBarcodeDetector = typeof window !== "undefined" && "BarcodeDetector" in window
let stream = null
let scanTimer = null

async function lookup(overrideCode) {
	if (overrideCode) code.value = overrideCode
	const q = code.value.trim()
	if (!q) return
	loading.value = true
	errorMessage.value = ""
	result.value = null
	try {
		const res = await call("casecentral.pwa.file_movement_pwa_action", {
			name: "",
			action: "scan",
			items: q,
		})
		if (!res || res.type === "not_found") {
			errorMessage.value = `No Case or Matter matched "${q}"`
		} else {
			result.value = res
		}
	} catch (err) {
		errorMessage.value = err?.message || "Scan lookup failed"
	} finally {
		loading.value = false
	}
}

function openResult() {
	if (!result.value) return
	const targetDt = result.value.type === "matter" ? "Matter" : "Case"
	const targetId =
		result.value.type === "matter"
			? result.value.matter
			: result.value.case_name || code.value
	router.push({ name: "DocFormEdit", params: { doctype: targetDt, name: targetId } })
}

async function startCamera() {
	if (!navigator.mediaDevices?.getUserMedia) {
		toast.error("Camera requires HTTPS and permission")
		return
	}
	try {
		stream = await navigator.mediaDevices.getUserMedia({
			video: { facingMode: { ideal: "environment" } },
		})
		cameraActive.value = true
		if (videoEl.value) {
			videoEl.value.srcObject = stream
			await videoEl.value.play()
		}
		const detector = new window.BarcodeDetector({
			formats: ["qr_code", "code_128", "code_39", "ean_13", "ean_8", "data_matrix"],
		})
		scanTimer = setInterval(async () => {
			if (!videoEl.value || videoEl.value.readyState < 2) return
			try {
				const codes = await detector.detect(videoEl.value)
				if (codes?.length && codes[0].rawValue) {
					const val = codes[0].rawValue.trim()
					stopCamera()
					toast.success(`Scanned: ${val}`)
					lookup(val)
				}
			} catch (_) {}
		}, 350)
	} catch (err) {
		stopCamera()
		toast.error(err?.message || "Unable to access camera")
	}
}

function stopCamera() {
	cameraActive.value = false
	if (scanTimer) {
		clearInterval(scanTimer)
		scanTimer = null
	}
	if (stream) {
		stream.getTracks().forEach((t) => t.stop())
		stream = null
	}
}

onBeforeUnmount(stopCamera)
</script>
