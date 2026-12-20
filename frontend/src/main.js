import { createApp } from "vue"
import { IonicVue } from "@ionic/vue"
import { Button } from "frappe-ui/src/components/Button"
import Badge from "frappe-ui/src/components/Badge.vue"
import Avatar from "frappe-ui/src/components/Avatar.vue"
import FeatherIcon from "frappe-ui/src/components/FeatherIcon.vue"
import FormControl from "frappe-ui/src/components/FormControl.vue"
import { setConfig, frappeRequest, resourcesPlugin } from "@/utils/frappe"

import App from "./App.vue"
import router from "./router"
import { session } from "@/data/session"
import { bootstrapResource, hydrateBootstrapFromBoot } from "@/data/bootstrap"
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
app.component("Badge", Badge)
app.component("Avatar", Avatar)
app.component("FeatherIcon", FeatherIcon)
app.component("FormControl", FormControl)

app.provide("$session", session)
app.provide("$boot", bootstrapResource)

// Hydrate bootstrap synchronously from window.frappe.boot (zero blocking API call on startup)
hydrateBootstrapFromBoot()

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
			hydrateBootstrapFromBoot()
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
