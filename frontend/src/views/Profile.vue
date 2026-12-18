<template>
	<BaseLayout pageTitle="Profile" :showBack="true" :hideProfile="true">
		<template #body>
			<div class="p-4 space-y-4">
				<div class="bg-white rounded-xl border border-gray-200 p-5 flex items-center gap-4">
					<Avatar
						:image="user.user_image"
						:label="user.full_name || 'U'"
						size="2xl"
					/>
					<div class="min-w-0">
						<div class="text-base font-bold text-gray-900 truncate">
							{{ user.full_name || user.name }}
						</div>
						<div class="text-xs text-gray-500 truncate">{{ user.name }}</div>
						<div class="text-xs text-gray-500 mt-1">
							{{ branding.app_title || "Case Central" }}
						</div>
					</div>
				</div>

				<div class="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
					<button
						v-if="!isStandalone"
						type="button"
						class="w-full flex items-center justify-between px-4 py-3.5 text-sm text-gray-800 hover:bg-gray-50"
						@click="openInstallPrompt"
					>
						<span class="flex items-center gap-3">
							<FeatherIcon name="download" class="h-4 w-4 text-gray-500" />
							Install App
						</span>
						<FeatherIcon name="chevron-right" class="h-4 w-4 text-gray-400" />
					</button>
					<a
						href="/app"
						class="flex items-center justify-between px-4 py-3.5 text-sm text-gray-800 hover:bg-gray-50"
					>
						<span class="flex items-center gap-3">
							<FeatherIcon name="monitor" class="h-4 w-4 text-gray-500" />
							Open Frappe Desk
						</span>
						<FeatherIcon name="external-link" class="h-4 w-4 text-gray-400" />
					</a>
					<button
						type="button"
						class="w-full flex items-center justify-between px-4 py-3.5 text-sm text-red-600 hover:bg-red-50"
						@click="logout"
					>
						<span class="flex items-center gap-3">
							<FeatherIcon name="log-out" class="h-4 w-4" />
							Sign Out
						</span>
					</button>
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { computed, inject } from "vue"
import BaseLayout from "@/components/BaseLayout.vue"

const session = inject("$session")
const boot = inject("$boot")

const user = computed(() => boot?.data?.user || {})
const branding = computed(() => boot?.data?.branding || {})

const isStandalone =
	typeof window !== "undefined" &&
	(window.matchMedia("(display-mode: standalone)").matches ||
		window.navigator.standalone === true)

function openInstallPrompt() {
	window.dispatchEvent(new Event("cc-open-install"))
}

function logout() {
	session.logout.submit()
}
</script>
