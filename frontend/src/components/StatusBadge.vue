<template>
	<Badge v-if="status" :variant="'subtle'" :theme="theme" size="sm">
		{{ status }}
	</Badge>
</template>

<script setup>
import { computed } from "vue"

const props = defineProps({
	status: { type: String, default: "" },
})

const theme = computed(() => {
	const v = String(props.status || "")
	if (
		[
			"Open",
			"Active",
			"Executed",
			"Received",
			"Available",
			"Completed",
			"DocType Created",
			"Closed",
			"Paid",
		].includes(v)
	) {
		return "green"
	}
	if (
		[
			"Working",
			"InProgress",
			"In-Progress",
			"Scheduled",
			"Incoming Created",
			"Taken Away / Incoming Created",
			"Pending Execution",
			"Template Uploaded",
		].includes(v)
	) {
		return "blue"
	}
	if (
		[
			"Pending",
			"Draft",
			"Taken Away",
			"Incoming Cancelled",
			"Issued",
			"Draft / No File",
			"Unpaid",
		].includes(v)
	) {
		return "orange"
	}
	if (["Cancelled", "Missing Files", "Expired", "Overdue"].includes(v)) {
		return "red"
	}
	return "gray"
})
</script>
