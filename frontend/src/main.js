import { createApp } from "vue"
import { IonicVue } from "@ionic/vue"
import {
	Button,
	Input,
	Badge,
	Avatar,
	FeatherIcon,
	FormControl,
	setConfig,
	frappeRequest,
	resourcesPlugin,
} from "frappe-ui"

import App from "./App.vue"
import router from "./router"
import { session } from "@/data/session"
import { bootstrapResource } from "@/data/bootstrap"
import dayjs from "@/utils/dayjs"
import getIonicConfig from "@/utils/ionicConfig"

import "@ionic/vue/css/core.css"
import "./theme/variables.css"
import "./main.css"

const app = createApp(App)

setConfig("resourceFetcher", frappeRequest)
app.use(resourcesPlugin)
app.use(router)
app.use(IonicVue, getIonicConfig())

app.component("Button", Button)
app.component("Input", Input)
app.component("Badge", Badge)
app.component("Avatar", Avatar)
app.component("FeatherIcon", FeatherIcon)
app.component("FormControl", FormControl)

app.provide("$session", session)
app.provide("$boot", bootstrapResource)
app.provide("$dayjs", dayjs)

router.beforeEach(async (to, _, next) => {
	let isLoggedIn = session.isLoggedIn

	if (isLoggedIn && !bootstrapResource.data) {
		try {
			await bootstrapResource.reload()
		} catch (e) {
			isLoggedIn = false
			session.user = null
		}
	}

	if (!isLoggedIn && to.name !== "Login") {
		return next({ name: "Login" })
	}
	if (isLoggedIn && to.name === "Login") {
		return next({ name: "Home" })
	}
	next()
})

router.isReady().then(async () => {
	if (import.meta.env.DEV && !window.frappe?.boot) {
		try {
			const boot = await frappeRequest({
				url: "/api/method/casecentral.www.casecentral_app.get_context_for_dev",
			})
			if (!window.frappe) window.frappe = {}
			window.frappe.boot = boot
		} catch (_) {}
	}
	if ("serviceWorker" in navigator) {
		navigator.serviceWorker
			.register("/api/method/casecentral.pwa.service_worker", {
				scope: "/casecentral",
			})
			.catch(() => {})
	}
	app.mount("#app")
})
