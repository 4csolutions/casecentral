<template>
	<ion-page>
		<ion-content class="ion-no-padding">
			<div class="min-h-screen flex items-center justify-center bg-[#f4f5f6] px-4 py-10">
				<div class="w-full max-w-sm bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
					<div class="flex flex-col items-center text-center mb-6">
						<img
							:src="branding.app_logo || '/assets/casecentral/images/pwa-192x192.png'"
							alt="Case Central"
							class="h-14 w-14 rounded-xl mb-3 shadow-sm"
						/>
						<h1 class="text-xl font-bold text-gray-900">
							{{ branding.app_title || "Case Central" }}
						</h1>
						<p class="text-xs text-gray-500 mt-1">
							Legal Practice Management
						</p>
					</div>

					<form class="space-y-4" @submit.prevent="submit">
						<FormControl
							v-model="email"
							type="text"
							label="Email or Username"
							placeholder="user@firm.com"
							required
						/>
						<FormControl
							v-model="password"
							type="password"
							label="Password"
							placeholder="••••••••"
							required
						/>

						<div
							v-if="errorMessage"
							class="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700"
						>
							{{ errorMessage }}
						</div>

						<Button
							type="submit"
							variant="solid"
							size="lg"
							class="w-full"
							:loading="loading"
						>
							Sign In
						</Button>
					</form>
				</div>
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { ref, computed, inject } from "vue"
import { IonPage, IonContent } from "@ionic/vue"

const session = inject("$session")
const email = ref("")
const password = ref("")
const loading = ref(false)
const errorMessage = ref("")

const branding = computed(() => window.frappe?.boot?.branding || {})

async function submit() {
	errorMessage.value = ""
	loading.value = true
	try {
		await session.login(email.value.trim(), password.value)
	} catch (err) {
		errorMessage.value = err?.message || "Invalid credentials"
	} finally {
		loading.value = false
	}
}
</script>
