<template>
	<ion-app>
		<ion-router-outlet id="main-content" />
		<Toasts />
		<InstallPrompt />
	</ion-app>
</template>

<script setup>
import { IonApp, IonRouterOutlet } from "@ionic/vue"
import { Toasts } from "@/utils/frappe"
import InstallPrompt from "@/components/InstallPrompt.vue"
</script>
