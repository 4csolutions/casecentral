<template>
	<ion-page>
		<ion-header class="ion-no-border">
			<div class="w-full bg-white shadow-sm">
				<div class="max-w-2xl mx-auto flex items-center justify-between px-4 py-3 gap-2">
					<div class="flex items-center gap-2 min-w-0">
						<button
							v-if="showBack"
							type="button"
							class="p-1.5 -ml-1.5 rounded-lg text-gray-700 hover:bg-gray-100 active:scale-95 transition"
							aria-label="Back"
							@click="goBack"
						>
							<FeatherIcon name="chevron-left" class="h-5 w-5" />
						</button>
						<h1 class="text-lg font-bold text-gray-900 truncate">
							{{ pageTitle || brandTitle }}
						</h1>
					</div>

					<div class="flex items-center gap-2 shrink-0">
						<slot name="header-actions" />
						<router-link
							v-if="!hideProfile"
							:to="{ name: 'Profile' }"
							class="flex items-center"
							aria-label="Profile"
						>
							<Avatar
								:image="user?.user_image"
								:label="user?.full_name || 'U'"
								size="lg"
							/>
						</router-link>
					</div>
				</div>
			</div>
		</ion-header>

		<ion-content class="ion-no-padding">
			<ion-refresher v-if="refreshable" slot="fixed" @ionRefresh="onRefresh">
				<ion-refresher-content />
			</ion-refresher>
			<div class="max-w-2xl mx-auto w-full min-h-full pb-20">
				<slot name="body" />
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject } from "vue"
import { useRouter } from "vue-router"
import {
	IonPage,
	IonHeader,
	IonContent,
	IonRefresher,
	IonRefresherContent,
} from "@ionic/vue"

const props = defineProps({
	pageTitle: { type: String, default: "" },
	showBack: { type: Boolean, default: false },
	hideProfile: { type: Boolean, default: false },
	refreshable: { type: Boolean, default: false },
})

const emit = defineEmits(["refresh"])

const router = useRouter()
const boot = inject("$boot")

const user = computed(() => boot?.data?.user || {})
const brandTitle = computed(
	() => boot?.data?.branding?.app_title || "Case Central"
)

function goBack() {
	if (window.history.length > 1) {
		router.back()
	} else {
		router.replace({ name: "Home" })
	}
}

async function onRefresh(event) {
	try {
		await new Promise((resolve) => {
			emit("refresh", resolve)
			setTimeout(resolve, 1500)
		})
	} finally {
		event.target.complete()
	}
}
</script>
