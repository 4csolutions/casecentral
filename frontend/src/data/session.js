import { computed, reactive } from "vue"
import { createResource, call } from "@/utils/frappe"
import router from "@/router"
import { bootstrapResource } from "@/data/bootstrap"

export function sessionUser() {
	const cookies = new URLSearchParams(document.cookie.split("; ").join("&"))
	let user = cookies.get("user_id")
	if (user === "Guest") {
		user = null
	}
	return user
}

export const session = reactive({
	login: async (email, password) => {
		const response = await call("login", { usr: email, pwd: password })
		if (response?.message === "Logged In" || response === "Logged In") {
			session.user = sessionUser()
			await bootstrapResource.reload()
			router.replace({ name: "Home" })
		}
		return response
	},
	logout: createResource({
		url: "logout",
		onSuccess() {
			bootstrapResource.reset()
			session.user = null
			router.replace({ name: "Login" })
			window.location.reload()
		},
	}),
	user: sessionUser(),
	isLoggedIn: computed(() => Boolean(session.user)),
})
