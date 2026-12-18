<template>
	<div class="flex flex-col items-center justify-center py-10 px-4 text-center">
		<div
			class="h-12 w-12 rounded-full bg-gray-100 flex items-center justify-center text-gray-400 mb-3"
		>
			<FeatherIcon :name="icon" class="h-6 w-6" />
		</div>
		<p class="text-sm font-medium text-gray-700">{{ message }}</p>
		<p v-if="description" class="text-xs text-gray-500 mt-1">{{ description }}</p>
	</div>
</template>

<script setup>
defineProps({
	message: { type: String, default: "No records found" },
	description: { type: String, default: "" },
	icon: { type: String, default: "inbox" },
})
</script>
