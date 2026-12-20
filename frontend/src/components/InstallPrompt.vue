<template>
	<!-- Native Android / Chromium Install Dialog (matches Frappe HRMS) -->
	<Dialog v-model="showDialog">
		<template #body-title>
			<h2 class="text-lg font-bold text-gray-900">Install {{ brandTitle }}</h2>
		</template>
		<template #body-content>
			<p class="text-sm text-gray-600">
				Get the app on your device for easy access & a better experience.
			</p>
		</template>
		<template #actions>
			<Button variant="solid" class="w-full py-2.5" @click="install">
				<template #prefix>
					<FeatherIcon name="download" class="h-4 w-4" />
				</template>
				Install App
			</Button>
		</template>
	</Dialog>

	<!-- iOS Safari / Mobile Browser Install Banner -->
	<div
		v-if="showMobileBanner && !showDialog"
		class="fixed bottom-16 left-3 right-3 z-50 max-w-md mx-auto rounded-xl bg-blue-50 border border-blue-200 p-4 shadow-xl"
	>
		<div class="flex items-start justify-between gap-2 mb-1.5">
			<div class="flex items-center gap-2.5">
				<img
					:src="'/assets/casecentral/images/pwa-192x192.png'"
					alt="Case Central"
					class="h-8 w-8 rounded-lg shrink-0"
				/>
				<span class="text-sm font-bold text-gray-900">
					Install {{ brandTitle }}
				</span>
			</div>
			<button
				type="button"
				class="p-1 text-gray-500 hover:text-gray-900"
				aria-label="Dismiss"
				@click="dismiss"
			>
				<FeatherIcon name="x" class="h-4 w-4" />
			</button>
		</div>

		<div v-if="isIos" class="text-xs text-gray-700 space-y-1.5">
			<p>Get the app on your iPhone for quick access.</p>
			<p class="flex items-center gap-1 font-medium text-gray-900">
				<span>Tap</span>
				<FeatherIcon name="share" class="h-3.5 w-3.5 text-blue-600 inline" />
				<span>and then "Add to Home Screen"</span>
			</p>
		</div>
		<div v-else class="text-xs text-gray-700 space-y-2">
			<p>Add {{ brandTitle }} to your Home Screen for a full-screen mobile experience.</p>
			<Button v-if="deferredPrompt" variant="solid" size="sm" class="w-full" @click="install">
				<template #prefix>
					<FeatherIcon name="download" class="h-3.5 w-3.5" />
				</template>
				Install App
			</Button>
			<p v-else class="font-medium text-gray-900">
				Tap your browser menu (⋮) → "Install app" or "Add to Home Screen"
			</p>
		</div>
	</div>
</template>

<script setup>
import { ref, computed, inject, onMounted, onBeforeUnmount } from "vue"
import Dialog from "frappe-ui/src/components/Dialog.vue"

const boot = inject("$boot")
const brandTitle = computed(() => boot?.data?.branding?.app_title || "Case Central")

const deferredPrompt = ref(null)
const showDialog = ref(false)
const showMobileBanner = ref(false)

const isIos =
	typeof navigator !== "undefined" &&
	/iphone|ipad|ipod/i.test(navigator.userAgent || "")

const isMobile =
	typeof navigator !== "undefined" &&
	(/android|iphone|ipad|ipod|mobile/i.test(navigator.userAgent || "") ||
		(typeof window !== "undefined" && window.innerWidth <= 768))

function isStandalone() {
	return (
		window.matchMedia("(display-mode: standalone)").matches ||
		window.navigator.standalone === true
	)
}

function handleBeforeInstall(e) {
	e.preventDefault()
	deferredPrompt.value = e
	if (isStandalone()) return
	if (isIos) {
		showMobileBanner.value = true
	} else {
		showDialog.value = true
	}
}

function handleAppInstalled() {
	showDialog.value = false
	showMobileBanner.value = false
	deferredPrompt.value = null
}

function handleManualOpen() {
	if (isStandalone()) return
	if (deferredPrompt.value) {
		showDialog.value = true
	} else {
		showMobileBanner.value = true
	}
}

async function install() {
	if (!deferredPrompt.value) return
	deferredPrompt.value.prompt()
	await deferredPrompt.value.userChoice
	deferredPrompt.value = null
	showDialog.value = false
	showMobileBanner.value = false
}

function dismiss() {
	sessionStorage.setItem("cc_pwa_install_dismissed", "1")
	showMobileBanner.value = false
}

onMounted(() => {
	window.addEventListener("beforeinstallprompt", handleBeforeInstall)
	window.addEventListener("appinstalled", handleAppInstalled)
	window.addEventListener("cc-open-install", handleManualOpen)

	if (!isStandalone() && sessionStorage.getItem("cc_pwa_install_dismissed") !== "1") {
		if (isIos || isMobile) {
			showMobileBanner.value = true
		}
	}
})

onBeforeUnmount(() => {
	window.removeEventListener("beforeinstallprompt", handleBeforeInstall)
	window.removeEventListener("appinstalled", handleAppInstalled)
	window.removeEventListener("cc-open-install", handleManualOpen)
})
</script>
