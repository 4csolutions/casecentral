<template>
	<span
		v-if="status"
		class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap"
		:class="badgeClass"
	>
		<span class="h-1.5 w-1.5 rounded-full shrink-0" :class="dotClass" />
		<span>{{ status }}</span>
	</span>
</template>

<script setup>
import { computed } from "vue"

const props = defineProps({
	status: { type: String, default: "" },
	doctype: { type: String, default: "" },
})

// Exact backend color mapping from DocType states & *_list.js get_indicator
const DOCTYPE_STATUS_COLORS = {
	Case: {
		Pending: "yellow",
		InProgress: "orange",
		Disposed: "green",
		Closed: "green",
		NOC: "red",
	},
	Matter: {
		Open: "orange",
		Working: "blue",
		Completed: "green",
		Cancelled: "red",
		Pending: "gray",
	},
	"Customer Appointment": {
		Open: "orange",
		Scheduled: "yellow",
		Closed: "green",
		Cancelled: "red",
		Expired: "gray",
	},
	"File Movement": {
		Received: "green",
		"Missing Files": "red",
		"Taken Away / Incoming Created": "blue",
		"Incoming Created": "blue",
		"Taken Away": "orange",
		"Incoming Cancelled": "orange",
		Cancelled: "red",
		Draft: "gray",
	},
	"Postal Order": {
		Posted: "light-blue",
		Delivered: "blue",
		"Delivered RPAD": "green",
		Undelivered: "red",
	},
	Task: {
		Open: "orange",
		Working: "orange",
		"Pending Review": "orange",
		Overdue: "red",
		Completed: "green",
		Cancelled: "gray",
	},
	"Sales Invoice": {
		Paid: "green",
		Unpaid: "orange",
		Overdue: "red",
		Draft: "gray",
		Cancelled: "red",
		"Partly Paid": "yellow",
	},
	Caveat: {
		Active: "green",
		Expired: "red",
	},
	Book: {
		Available: "green",
		Issued: "orange",
	},
	"Lend Book": {
		Returned: "green",
		Issued: "orange",
	},
}

const FALLBACK_COLORS = {
	Completed: "green",
	Disposed: "green",
	Closed: "green",
	Received: "green",
	Active: "green",
	Available: "green",
	Returned: "green",
	Paid: "green",
	"Delivered RPAD": "green",
	"DocType Created": "green",
	Executed: "green",

	Working: "blue",
	Delivered: "blue",
	"Taken Away / Incoming Created": "blue",
	"Incoming Created": "blue",
	"Template Uploaded": "blue",

	Posted: "light-blue",

	Scheduled: "yellow",
	"Partly Paid": "yellow",

	Open: "orange",
	InProgress: "orange",
	"In-Progress": "orange",
	"Taken Away": "orange",
	"Incoming Cancelled": "orange",
	"Pending Review": "orange",
	Pending: "orange",
	Issued: "orange",
	Unpaid: "orange",

	Cancelled: "red",
	"Missing Files": "red",
	NOC: "red",
	Overdue: "red",
	Undelivered: "red",

	Draft: "gray",
	Expired: "gray",
	"Draft / No File": "gray",
}

const color = computed(() => {
	const v = String(props.status || "").trim()
	if (!v) return "gray"
	const dtMap = props.doctype ? DOCTYPE_STATUS_COLORS[props.doctype] : null
	if (dtMap && dtMap[v]) return dtMap[v]
	return FALLBACK_COLORS[v] || "gray"
})

const COLOR_STYLES = {
	green: {
		badge: "bg-green-50 text-green-700",
		dot: "bg-green-500",
	},
	blue: {
		badge: "bg-blue-50 text-blue-700",
		dot: "bg-blue-500",
	},
	"light-blue": {
		badge: "bg-sky-50 text-sky-700",
		dot: "bg-sky-500",
	},
	yellow: {
		badge: "bg-yellow-50 text-yellow-800",
		dot: "bg-yellow-500",
	},
	orange: {
		badge: "bg-orange-50 text-orange-700",
		dot: "bg-orange-500",
	},
	red: {
		badge: "bg-red-50 text-red-700",
		dot: "bg-red-500",
	},
	gray: {
		badge: "bg-gray-100 text-gray-700",
		dot: "bg-gray-400",
	},
}

const badgeClass = computed(() => (COLOR_STYLES[color.value] || COLOR_STYLES.gray).badge)
const dotClass = computed(() => (COLOR_STYLES[color.value] || COLOR_STYLES.gray).dot)
</script>
