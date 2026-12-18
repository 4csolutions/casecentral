<template>
	<div
		v-if="showBanner"
		class="fixed bottom-16 left-3 right-3 z-50 max-w-md mx-auto rounded-xl bg-gray-900 text-white p-3.5 shadow-xl flex items-center justify-between gap-3"
	>
		<div class="flex items-center gap-3 min-w-0">
			<img
				:src="'/assets/casecentral/images/pwa-192x192.png'"
				alt="Case Central"
				class="h-10 w-10 rounded-lg shrink-0"
			/>
			<div class="min-w-0">
				<div class="text-sm font-semibold truncate">Install Case Central</div>
				<div class="text-xs text-gray-300 truncate">
					{{
						deferredPrompt
							? "Add to your home screen for quick access"
							: "Tap Share → Add to Home Screen"
					}}
				</div>
			</div>
		</div>
		<div class="flex items-center gap-1.5 shrink-0">
			<Button v-if="deferredPrompt" variant="solid" size="sm" @click="install">
				Install
			</Button>
			<button
				type="button"
				class="p-1.5 text-gray-400 hover:text-white"
				aria-label="Dismiss"
				@click="dismiss"
			>
				<FeatherIcon name="x" class="h-4 w-4" />
			</button>
		</div>
	</div>
</template>

<script setup>
import { ref, onMounted } from "vue"

const deferredPrompt = ref(null)
const showBanner = ref(false)

onMounted(() => {
	const standalone =
		window.matchMedia("(display-mode: standalone)").matches ||
		window.navigator.standalone === true
	if (standalone || sessionStorage.getItem("cc_pwa_install_dismissed") === "1") {
		return
	}

	window.addEventListener("beforeinstallprompt", (e) => {
		e.preventDefault()
		deferredPrompt.value = e
		showBanner.value = true
	})

	window.addEventListener("appinstalled", () => {
		deferredPrompt.value = null
		showBanner.value = false
	})
})

async function install() {
	if (!deferredPrompt.value) return
	deferredPrompt.value.prompt()
	await deferredPrompt.value.userChoice
	deferredPrompt.value = null
	showBanner.value = false
}

function dismiss() {
	sessionStorage.setItem("cc_pwa_install_dismissed", "1")
	showBanner.value = false
}
</script>
