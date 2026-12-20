export { default as call } from "frappe-ui/src/utils/call.js"
export { frappeRequest } from "frappe-ui/src/utils/frappeRequest.js"
export { setConfig } from "frappe-ui/src/utils/config.js"
export { createResource, resourcesPlugin } from "frappe-ui/src/resources/index.js"
export { Toasts } from "frappe-ui/src/components/toast.js"

import { toast as rawToast } from "frappe-ui/src/components/toast.js"

export function toast(options) {
	return rawToast(options)
}

toast.success = (title) =>
	rawToast({
		title: String(title || "Success"),
		icon: "check",
		iconClasses: "text-green-600",
	})

toast.error = (title) =>
	rawToast({
		title: String(title || "Error"),
		icon: "alert-circle",
		iconClasses: "text-red-600",
	})

toast.info = (title) =>
	rawToast({
		title: String(title || ""),
		icon: "info",
		iconClasses: "text-blue-600",
	})
