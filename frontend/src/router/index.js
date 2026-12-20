import { createRouter, createWebHistory } from "@ionic/vue-router"
import TabbedView from "@/views/TabbedView.vue"
import Home from "@/views/Home.vue"

const routes = [
	{
		path: "/",
		redirect: "/home",
	},
	{
		path: "/",
		component: TabbedView,
		children: [
			{
				path: "",
				redirect: "/home",
			},
			{
				path: "/home",
				name: "Home",
				component: Home,
			},
			{
				path: "/cases",
				name: "CasesTab",
				component: () => import("@/views/DoctypeListView.vue"),
				props: { fixedDoctype: "Case" },
			},
			{
				path: "/matters",
				name: "MattersTab",
				component: () => import("@/views/DoctypeListView.vue"),
				props: { fixedDoctype: "Matter" },
			},
			{
				path: "/reports",
				name: "Reports",
				component: () => import("@/views/ReportsView.vue"),
			},
			{
				path: "/apps",
				name: "Apps",
				component: () => import("@/views/AppsView.vue"),
			},
		],
	},
	{
		path: "/login",
		name: "Login",
		component: () => import("@/views/Login.vue"),
	},
	{
		path: "/profile",
		name: "Profile",
		component: () => import("@/views/Profile.vue"),
	},
	{
		path: "/dashboard",
		name: "Dashboard",
		component: () => import("@/views/DashboardView.vue"),
	},
	{
		path: "/scanner",
		name: "Scanner",
		component: () => import("@/views/ScannerView.vue"),
	},
	{
		path: "/generate-docx",
		name: "GenerateDocx",
		component: () => import("@/views/GenerateDocxView.vue"),
	},
	{
		path: "/doctype/:doctype",
		name: "DoctypeList",
		component: () => import("@/views/DoctypeListView.vue"),
	},
	{
		path: "/doctype/:doctype/new",
		name: "DocFormNew",
		component: () => import("@/views/DocFormView.vue"),
	},
	{
		path: "/doctype/:doctype/:name(.*)",
		name: "DocFormEdit",
		component: () => import("@/views/DocFormView.vue"),
	},
	{
		path: "/:pathMatch(.*)*",
		redirect: "/home",
	},
]

const router = createRouter({
	history: createWebHistory("/casecentral"),
	routes,
})

export default router
