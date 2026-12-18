<template>
	<ion-tab-bar
		slot="bottom"
		class="bg-white border-t border-gray-200 py-1.5 standalone:pb-safe-bottom"
	>
		<ion-tab-button
			v-for="item in tabItems"
			:key="item.name"
			:tab="item.name"
			:href="item.route"
			:class="[
				'bg-white text-[11px] space-y-1 transition active:scale-95',
				isActive(item)
					? 'text-gray-900 font-semibold'
					: 'text-gray-500 font-normal',
			]"
		>
			<FeatherIcon :name="item.icon" class="h-5 w-5" />
			<span>{{ item.title }}</span>
		</ion-tab-button>
	</ion-tab-bar>
</template>

<script setup>
import { useRoute } from "vue-router"
import { IonTabBar, IonTabButton } from "@ionic/vue"

const route = useRoute()

const tabItems = [
	{ name: "Home", title: "Home", icon: "home", route: "/casecentral-app/home", path: "/home" },
	{ name: "CasesTab", title: "Cases", icon: "briefcase", route: "/casecentral-app/cases", path: "/cases" },
	{ name: "MattersTab", title: "Matters", icon: "folder", route: "/casecentral-app/matters", path: "/matters" },
	{ name: "Reports", title: "Diary", icon: "calendar", route: "/casecentral-app/reports", path: "/reports" },
	{ name: "Apps", title: "More", icon: "grid", route: "/casecentral-app/apps", path: "/apps" },
]

function isActive(item) {
	return route.path === item.path || route.name === item.name
}
</script>
