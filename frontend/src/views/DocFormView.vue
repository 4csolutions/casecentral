<template>
	<BaseLayout :pageTitle="headerTitle" :showBack="true">
		<template #header-actions>
			<Button
				v-if="docName && ravenInstalled"
				variant="outline"
				size="sm"
				title="Send a Raven"
				@click="ravenOpen = true"
			>
				<FeatherIcon name="send" class="h-3.5 w-3.5" />
			</Button>
			<Button
				v-if="docName && hasConnections"
				variant="outline"
				size="sm"
				@click="openConnectionsSheet"
			>
				<template #prefix>
					<FeatherIcon name="link" class="h-3.5 w-3.5" />
				</template>
				<span v-if="connectionsLoaded">{{ totalConnectedCount }}</span>
			</Button>
			<Button
				v-if="canSubmit"
				variant="subtle"
				theme="blue"
				size="sm"
				:loading="actionBusy"
				@click="submitOrCancel('submit')"
			>
				Submit
			</Button>
			<Button
				v-if="canCancel"
				variant="subtle"
				theme="red"
				size="sm"
				:loading="actionBusy"
				@click="submitOrCancel('cancel')"
			>
				Cancel
			</Button>
			<Button
				v-if="canSave"
				variant="solid"
				size="sm"
				:loading="saving"
				@click="saveDoc"
			>
				Save
			</Button>
		</template>

		<template #body>
			<div class="p-4 space-y-4">
				<div v-if="loading" class="bg-white rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-500">
					Loading {{ doctype }}...
				</div>

				<div v-else-if="errorMessage" class="rounded-xl bg-red-50 border border-red-200 p-4 text-sm text-red-700">
					{{ errorMessage }}
				</div>

				<template v-else-if="meta">
					<!-- DocType Action Banners -->
					<div
						v-if="doctype === 'Matter' && docName && billingInfo"
						class="bg-white rounded-xl border border-gray-200 p-3.5 shadow-sm"
					>
						<div class="text-xs font-semibold text-gray-500 mb-2">Matter Billing Summary</div>
						<div class="flex flex-wrap gap-2">
							<Badge theme="blue" variant="subtle">
								Billing: {{ billingInfo.currency || "" }} {{ Number(billingInfo.total_billing || 0).toFixed(2) }}
							</Badge>
							<Badge theme="orange" variant="subtle">
								Unpaid: {{ billingInfo.currency || "" }} {{ Number(billingInfo.total_unpaid || 0).toFixed(2) }}
							</Badge>
							<Badge theme="green" variant="subtle">
								Advances: {{ billingInfo.currency || "" }} {{ Number(billingInfo.total_advances || 0).toFixed(2) }}
							</Badge>
						</div>
					</div>

					<div
						v-if="doctype === 'File Movement' && docName && form.docstatus === 1"
						class="bg-white rounded-xl border border-gray-200 p-3.5 flex flex-wrap items-center justify-between gap-2 shadow-sm"
					>
						<div class="flex items-center gap-2">
							<span class="text-xs font-semibold text-gray-700">File Movement</span>
							<StatusBadge :status="form.status" doctype="File Movement" />
						</div>
						<div class="flex gap-2">
							<Button
								v-if="!form.has_incoming && form.status !== 'Received' && form.status !== 'Cancelled'"
								variant="solid"
								size="sm"
								@click="runFmAction('create_incoming')"
							>
								Create Incoming
							</Button>
							<Button
								v-if="form.has_incoming && form.status !== 'Cancelled'"
								variant="subtle"
								theme="red"
								size="sm"
								@click="runFmAction('cancel_incoming')"
							>
								Cancel Incoming
							</Button>
						</div>
					</div>

					<div
						v-if="doctype === 'Legal Templates' && docName"
						class="bg-blue-50 rounded-xl border border-blue-200 p-3.5 flex flex-wrap items-center justify-between gap-2"
					>
						<span class="text-xs font-semibold text-blue-900">Legal Template Actions</span>
						<div class="flex flex-wrap gap-2">
							<Button
								v-if="form.template_file"
								variant="solid"
								size="sm"
								@click="router.push({ name: 'GenerateDocx', query: { template: docName } })"
							>
								Generate .docx
							</Button>
							<Button
								v-if="form.related_doctype"
								variant="outline"
								size="sm"
								class="bg-white"
								@click="router.push({ name: 'DoctypeList', params: { doctype: form.related_doctype } })"
							>
								Open {{ form.related_doctype }}
							</Button>
							<Button
								v-else-if="form.template_file"
								variant="outline"
								size="sm"
								class="bg-white"
								@click="createTemplateDoctype"
							>
								Create DocType
							</Button>
						</div>
					</div>

					<div
						v-if="doctype === 'Legal Notice' && docName && form.docstatus === 1"
						class="bg-white rounded-xl border border-gray-200 p-3.5 flex items-center justify-between gap-2 shadow-sm"
					>
						<span class="text-xs font-semibold text-gray-700">Legal Notice Actions</span>
						<Button variant="solid" size="sm" @click="createPostalOrders">
							Create Postal Orders
						</Button>
					</div>

					<div
						v-if="doctype === 'Customer Appointment' && docName"
						class="bg-white rounded-xl border border-gray-200 p-3.5 flex flex-wrap items-center justify-between gap-2 shadow-sm"
					>
						<div>
							<div class="text-xs font-semibold text-gray-700">Appointment Actions</div>
							<a
								v-if="form.google_meet_link"
								:href="form.google_meet_link"
								target="_blank"
								rel="noopener noreferrer"
								class="text-xs text-blue-600 hover:underline"
							>
								Join Google Meet
							</a>
						</div>
						<div v-if="form.status === 'Open' || form.status === 'Scheduled'" class="flex gap-2">
							<Button variant="solid" size="sm" @click="startAppointmentTimesheet">
								Start (Timesheet)
							</Button>
							<Button variant="subtle" theme="red" size="sm" @click="cancelAppointment">
								Cancel
							</Button>
						</div>
					</div>

					<div
						v-if="doctype === 'Book'"
						class="bg-white rounded-xl border border-gray-200 p-3.5 flex flex-wrap items-center justify-between gap-2 shadow-sm"
					>
						<span class="text-xs font-semibold text-gray-700">Library Book Actions</span>
						<div class="flex gap-2">
							<Button variant="outline" size="sm" @click="fetchBookByIsbn">
								Fetch by ISBN
							</Button>
							<Button
								v-if="docName && form.status === 'Available'"
								variant="solid"
								size="sm"
								@click="openNewWithDefaults('Lend Book', { book_id: docName })"
							>
								Lend Book
							</Button>
						</div>
					</div>

					<div
						v-if="doctype === 'Sales Invoice'"
						class="bg-white rounded-xl border border-gray-200 p-3.5 space-y-2 shadow-sm"
					>
						<div class="flex items-center justify-between gap-2">
							<span class="text-xs font-semibold text-gray-700">Matter Billing</span>
							<Button variant="outline" size="sm" @click="loadUninvoicedServices">
								Fetch Legal Services
							</Button>
						</div>
						<div v-if="uninvoicedServices.length" class="pt-2 border-t border-gray-100 space-y-2">
							<label
								v-for="(svc, idx) in uninvoicedServices"
								:key="idx"
								class="flex items-center gap-2 text-xs text-gray-800"
							>
								<input v-model="svc._selected" type="checkbox" class="rounded" />
								<span class="font-medium">{{ svc.service || svc.reference_name }}</span>
								<span class="text-gray-400">({{ svc.reference_name }})</span>
							</label>
							<div class="flex justify-end gap-2">
								<Button variant="subtle" size="sm" @click="uninvoicedServices = []">Close</Button>
								<Button variant="solid" size="sm" @click="addSelectedServicesToInvoice">
									Add Selected Services
								</Button>
							</div>
						</div>
					</div>

					<!-- Linked Legal Templates -->
					<div
						v-if="docName && linkedTemplates.length"
						class="bg-gray-900 text-white rounded-xl p-3.5 flex flex-wrap items-center justify-between gap-2"
					>
						<div>
							<div class="text-xs font-semibold">Legal Document Template</div>
							<div class="text-[11px] text-gray-400">Generate populated Word (.docx)</div>
						</div>
						<div class="flex items-center gap-2">
							<select
								v-if="linkedTemplates.length > 1"
								v-model="selectedLinkedTemplate"
								class="rounded-lg bg-gray-800 border border-gray-700 px-2 py-1 text-xs text-white"
							>
								<option v-for="t in linkedTemplates" :key="t.name" :value="t.name">
									{{ t.template_name || t.name }}
								</option>
							</select>
							<Button variant="solid" size="sm" @click="generateLinkedDocx">
								Download .docx
							</Button>
						</div>
					</div>

					<!-- ERPNext-style Clickable Form Tabs -->
					<div
						v-if="visibleTabs.length > 1"
						class="sticky top-0 z-10 -mx-4 px-4 py-2 bg-[#f4f5f6]/95 backdrop-blur border-b border-gray-200"
					>
						<div class="flex gap-1.5 overflow-x-auto hide-scrollbar">
							<button
								v-for="tab in visibleTabs"
								:key="tab.id"
								type="button"
								class="px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition shrink-0 flex items-center gap-1.5"
								:class="
									activeTabId === tab.id
										? 'bg-gray-900 text-white shadow-sm'
										: 'bg-white text-gray-600 border border-gray-200 hover:text-gray-900'
								"
								@click="activeTabId = tab.id"
							>
								<span>{{ tab.label }}</span>
								<span
									v-if="tab.rowCount > 0"
									class="text-[10px] px-1.5 py-0.2 rounded-full"
									:class="
										activeTabId === tab.id
											? 'bg-white/20 text-white'
											: 'bg-gray-100 text-gray-600'
									"
								>
									{{ tab.rowCount }}
								</span>
							</button>
						</div>
					</div>

					<!-- Form Fields for Active Tab (with inline Child Tables in their exact section positions) -->
					<div class="bg-white rounded-xl border border-gray-200 p-4 space-y-3.5 shadow-sm">
						<template v-for="df in activeTabFields" :key="df.fieldname">
							<!-- Section Break -->
							<div
								v-if="df.fieldtype === 'Section Break'"
								class="pt-3 pb-1 border-b border-gray-200 text-xs font-bold uppercase tracking-wide text-gray-500"
							>
								{{ df.label }}
							</div>

							<!-- Inline Child Table -->
							<div
								v-else-if="df.fieldtype === 'Table' && df._childTable"
								class="rounded-xl border border-gray-200 overflow-hidden bg-gray-50/50"
							>
								<div class="px-3.5 py-2.5 bg-gray-50 border-b border-gray-200 flex items-center justify-between gap-2">
									<span class="text-xs font-semibold text-gray-800">
										{{ df._childTable.label }} ({{ (childTables[df.fieldname] || []).length }})
									</span>
									<Button
										v-if="canEditChildTable(df._childTable)"
										variant="outline"
										size="sm"
										class="bg-white"
										@click="addChildRowAndOpen(df._childTable)"
									>
										+ Add Row
									</Button>
								</div>

								<div v-if="(childTables[df.fieldname] || []).length" class="divide-y divide-gray-200 bg-white">
									<button
										v-for="(row, rIdx) in childTables[df.fieldname]"
										:key="rIdx"
										type="button"
										class="w-full px-3.5 py-3 flex items-center justify-between gap-3 text-left hover:bg-gray-50 active:bg-gray-100 transition"
										@click="openChildRowSheet(df._childTable, rIdx)"
									>
										<div class="min-w-0 flex-1 space-y-1">
											<div class="text-sm font-semibold text-gray-900 truncate">
												{{ childRowHeadline(df._childTable, row, rIdx) }}
											</div>
											<div
												v-if="childRowSummary(df._childTable, row).length"
												class="flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-gray-500"
											>
												<span
													v-for="item in childRowSummary(df._childTable, row)"
													:key="item.label"
													class="truncate max-w-full"
												>
													<span class="font-medium text-gray-400">{{ item.label }}:</span>
													{{ item.value }}
												</span>
											</div>
										</div>
										<FeatherIcon name="chevron-right" class="h-4 w-4 text-gray-400 shrink-0" />
									</button>
								</div>
								<div v-else class="px-3.5 py-4 text-center text-xs text-gray-400 bg-white">
									No rows yet
								</div>
							</div>

							<!-- Standard Field -->
							<div v-else>
								<label
									v-if="df.fieldtype !== 'Check'"
									class="block text-xs font-medium text-gray-600 mb-1"
								>
									{{ df.label }}
									<span v-if="df.reqd" class="text-red-500">*</span>
								</label>

								<!-- Check -->
								<label
									v-if="df.fieldtype === 'Check'"
									class="flex items-center gap-2.5 py-1 text-sm text-gray-800 cursor-pointer"
								>
									<input
										type="checkbox"
										:checked="Boolean(form[df.fieldname])"
										:disabled="isFieldReadOnly(df)"
										class="h-4 w-4 rounded border-gray-300"
										@change="onFieldChange(df, $event.target.checked ? 1 : 0)"
									/>
									<span>{{ df.label }}</span>
								</label>

								<!-- Select -->
								<select
									v-else-if="df.fieldtype === 'Select'"
									:value="form[df.fieldname] ?? ''"
									:disabled="isFieldReadOnly(df)"
									class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
									@change="onFieldChange(df, $event.target.value)"
								>
									<option
										v-for="opt in selectOptions(df)"
										:key="opt"
										:value="opt"
									>
										{{ opt || "-- Select --" }}
									</option>
								</select>

								<!-- Link -->
								<LinkField
									v-else-if="df.fieldtype === 'Link' && df.options"
									:modelValue="String(form[df.fieldname] ?? '')"
									:doctype="df.options"
									:filters="getDynamicLinkFilter(df.fieldname)?.filters || null"
									:customMethod="getDynamicLinkFilter(df.fieldname)?.customMethod || ''"
									:customArgs="getDynamicLinkFilter(df.fieldname)?.args || null"
									:disabled="isFieldReadOnly(df)"
									@update:modelValue="onFieldChange(df, $event)"
									@change="onLinkSelected(df, $event)"
								/>

								<!-- Barcode Scanner Field (e.g. File Movement Scan Outgoing / Incoming) -->
								<div
									v-else-if="df.fieldtype === 'Barcode' || df.options === 'Barcode'"
									class="space-y-2"
								>
									<div class="flex items-center gap-2">
										<input
											type="text"
											:value="form[df.fieldname] ?? ''"
											:disabled="isFieldReadOnly(df)"
											placeholder="Scan or enter Case / Matter ID..."
											class="flex-1 rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
											@input="onFieldChange(df, $event.target.value)"
											@keydown.enter.prevent="handleBarcodeScan(df.fieldname, form[df.fieldname])"
										/>
										<Button
											v-if="!isFieldReadOnly(df)"
											variant="outline"
											size="md"
											:loading="scanLoading"
											@click="handleBarcodeScan(df.fieldname, form[df.fieldname])"
										>
											Add
										</Button>
										<Button
											v-if="!isFieldReadOnly(df)"
											variant="solid"
											size="md"
											aria-label="Scan with Camera"
											@click="openCameraScanner(df.fieldname)"
										>
											<FeatherIcon name="camera" class="h-4 w-4" />
										</Button>
									</div>

									<!-- Multi-Case Matter Picker -->
									<div
										v-if="pendingMatterCases && pendingMatterCases.fieldname === df.fieldname"
										class="rounded-xl border border-blue-200 bg-blue-50 p-3 space-y-2"
									>
										<div class="flex items-center justify-between gap-2">
											<span class="text-xs font-semibold text-blue-900">
												Select Case from Matter {{ pendingMatterCases.matter }}
											</span>
											<button
												type="button"
												class="text-xs text-blue-700 hover:underline"
												@click="pendingMatterCases = null"
											>
												Cancel
											</button>
										</div>
										<div class="flex flex-wrap gap-1.5">
											<Button
												v-for="(c, idx) in pendingMatterCases.cases"
												:key="idx"
												variant="outline"
												size="sm"
												class="bg-white"
												@click="pickMatterCase(c)"
											>
												{{ c.case || c.name }}
											</Button>
											<Button variant="solid" size="sm" @click="pickAllMatterCases">
												+ Add All ({{ pendingMatterCases.cases.length }})
											</Button>
										</div>
									</div>
								</div>

								<!-- Attach / Attach Image -->
								<div
									v-else-if="df.fieldtype === 'Attach' || df.fieldtype === 'Attach Image'"
									class="flex items-center gap-2"
								>
									<input
										type="text"
										:value="form[df.fieldname] ?? ''"
										:disabled="isFieldReadOnly(df)"
										placeholder="File URL or upload..."
										class="flex-1 rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
										@input="onFieldChange(df, $event.target.value)"
									/>
									<label
										v-if="!isFieldReadOnly(df)"
										class="px-3 py-2 rounded-lg bg-gray-900 text-white text-xs font-medium cursor-pointer shrink-0"
									>
										Upload
										<input
											type="file"
											class="hidden"
											@change="uploadAttachment(df, $event)"
										/>
									</label>
								</div>

								<!-- Textarea / Text Editor -->
								<textarea
									v-else-if="['Small Text', 'Text', 'Long Text', 'Text Editor'].includes(df.fieldtype)"
									rows="3"
									:value="form[df.fieldname] ?? ''"
									:disabled="isFieldReadOnly(df)"
									class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
									@input="onTextFieldInput(df, $event.target.value)"
								/>

								<!-- Datetime -->
								<input
									v-else-if="df.fieldtype === 'Datetime'"
									type="datetime-local"
									:value="toDatetimeLocal(form[df.fieldname])"
									:disabled="isFieldReadOnly(df)"
									class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
									@input="onFieldChange(df, fromDatetimeLocal($event.target.value))"
								/>

								<!-- Default Input -->
								<input
									v-else
									:type="inputTypeFor(df)"
									step="any"
									:value="form[df.fieldname] ?? ''"
									:disabled="isFieldReadOnly(df)"
									class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
									@input="onFieldChange(df, $event.target.value)"
								/>
							</div>
						</template>
					</div>

					<!-- Connected Records Trigger -->
					<button
						v-if="docName && hasConnections"
						type="button"
						class="w-full bg-white rounded-xl border border-gray-200 px-4 py-3.5 flex items-center justify-between shadow-sm active:scale-[0.99] transition"
						@click="openConnectionsSheet"
					>
						<div class="flex items-center gap-2.5">
							<FeatherIcon name="link" class="h-4 w-4 text-gray-600" />
							<div class="text-left">
								<div class="text-sm font-semibold text-gray-900">Connections</div>
								<div class="text-xs text-gray-500">
									{{
										connectionsLoaded
											? `${totalConnectedCount} linked record${totalConnectedCount === 1 ? "" : "s"} across ${groupedConnections.length} group${groupedConnections.length === 1 ? "" : "s"}`
											: "Tap to view linked records"
									}}
								</div>
							</div>
						</div>
						<div class="flex items-center gap-2">
							<Badge v-if="connectionsLoaded && totalConnectedCount" theme="blue" variant="subtle" size="sm">
								{{ totalConnectedCount }}
							</Badge>
							<FeatherIcon name="chevron-up" class="h-4 w-4 text-gray-400" />
						</div>
					</button>
				</template>
			</div>

			<!-- Grouped Connections Bottom Drawer Sheet -->
			<ion-modal
				class="cc-sheet-modal"
				:is-open="connectionsOpen"
				:initial-breakpoint="0.7"
				:breakpoints="[0, 0.55, 0.7, 0.9]"
				@didDismiss="connectionsOpen = false"
			>
				<ion-header class="ion-no-border">
					<div class="bg-white border-b border-gray-200 px-4 pt-5 pb-3 flex items-center justify-between">
						<div>
							<h2 class="text-base font-bold text-gray-900">Connections</h2>
							<p class="text-xs text-gray-500">
								{{ doctype }}: {{ docName }}
							</p>
						</div>
						<button
							type="button"
							class="p-1.5 rounded-lg text-gray-500 hover:bg-gray-100"
							aria-label="Close"
							@click="connectionsOpen = false"
						>
							<FeatherIcon name="x" class="h-5 w-5" />
						</button>
					</div>
				</ion-header>

				<ion-content class="ion-padding" style="--background: #f4f5f6;">
					<div class="space-y-4 pb-16">
						<div
							v-if="connectionsLoading"
							class="bg-white rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-500"
						>
							Loading connections...
						</div>
						<div
							v-else-if="!groupedConnections.length"
							class="bg-white rounded-xl border border-gray-200 p-6 text-center text-sm text-gray-500"
						>
							No linked DocTypes available.
						</div>
						<div
							v-for="grp in groupedConnections"
							:key="grp.group"
							class="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm"
						>
							<div class="px-3.5 py-2.5 bg-gray-50 border-b border-gray-100 flex items-center justify-between">
								<span class="text-xs font-bold uppercase tracking-wide text-gray-600">
									{{ grp.group }}
								</span>
								<Badge v-if="grp.totalCount" theme="blue" variant="subtle" size="sm">
									{{ grp.totalCount }}
								</Badge>
							</div>
							<div class="divide-y divide-gray-100">
								<div
									v-for="conn in grp.links"
									:key="`${conn.doctype}-${conn.fieldname}`"
									class="p-3.5 space-y-2"
								>
									<div class="flex items-center justify-between gap-2">
										<div class="flex items-center gap-2 min-w-0">
											<span class="text-sm font-medium text-gray-900 truncate">
												{{ conn.doctype }}
											</span>
											<Badge
												:theme="(conn.count ?? conn.items.length) ? 'blue' : 'gray'"
												variant="subtle"
												size="sm"
											>
												{{ conn.count ?? conn.items.length }}
											</Badge>
										</div>
										<Button
											v-if="conn.can_create"
											variant="subtle"
											size="sm"
											@click="createConnectedDoc(conn.doctype, conn.fieldname)"
										>
											+ New
										</Button>
									</div>

									<div v-if="conn.items.length" class="flex flex-wrap gap-1.5">
										<Button
											v-for="id in conn.items"
											:key="id"
											variant="outline"
											size="sm"
											@click="openConnectedDoc(conn.doctype, id)"
										>
											{{ id }}
										</Button>
									</div>
									<div v-else class="text-xs text-gray-400">None yet</div>
								</div>
							</div>
						</div>
					</div>
				</ion-content>
			</ion-modal>

			<!-- Child Table Row Detail / Edit Drawer Sheet -->
			<ion-modal
				ref="childRowModalRef"
				class="cc-sheet-modal"
				:is-open="Boolean(activeChildRow)"
				:initial-breakpoint="0.85"
				:breakpoints="[0, 0.65, 0.85, 0.95]"
				@didDismiss="activeChildRow = null"
			>
				<template v-if="activeChildRow && activeChildRowObj">
					<ion-header class="ion-no-border">
						<div class="bg-white border-b border-gray-200 px-4 pt-5 pb-3 flex items-center justify-between gap-2">
							<div class="min-w-0">
								<h2 class="text-base font-bold text-gray-900 truncate">
									{{ activeChildRow.ct.label }} #{{ activeChildRow.rIdx + 1 }}
								</h2>
								<p class="text-xs text-gray-500 truncate">
									{{ canEditChildTable(activeChildRow.ct) ? "Tap fields to edit" : "Read-only row details" }}
								</p>
							</div>
							<div class="flex items-center gap-2 shrink-0">
								<Button variant="solid" size="sm" @click="closeChildRowSheet">
									Done
								</Button>
							</div>
						</div>
					</ion-header>

					<ion-content class="ion-padding" style="--background: #f4f5f6;">
						<div class="space-y-3.5 pb-16">
							<div class="bg-white rounded-xl border border-gray-200 p-4 space-y-3.5 shadow-sm">
								<div
									v-for="cf in activeChildFields"
									:key="cf.fieldname"
								>
									<label
										v-if="cf.fieldtype !== 'Check'"
										class="block text-xs font-medium text-gray-600 mb-1"
									>
										{{ cf.label }}
										<span v-if="cf.reqd" class="text-red-500">*</span>
									</label>

									<label
										v-if="cf.fieldtype === 'Check'"
										class="flex items-center gap-2.5 py-1 text-sm text-gray-800"
									>
										<input
											type="checkbox"
											:checked="Boolean(activeChildRowObj[cf.fieldname])"
											:disabled="!canEditChildTable(activeChildRow.ct) || cf.read_only"
											class="h-4 w-4 rounded border-gray-300"
											@change="activeChildRowObj[cf.fieldname] = $event.target.checked ? 1 : 0"
										/>
										<span>{{ cf.label }}</span>
									</label>

									<select
										v-else-if="cf.fieldtype === 'Select'"
										v-model="activeChildRowObj[cf.fieldname]"
										:disabled="!canEditChildTable(activeChildRow.ct) || cf.read_only"
										class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
									>
										<option v-for="opt in selectOptions(cf)" :key="opt" :value="opt">
											{{ opt || "-- Select --" }}
										</option>
									</select>

									<LinkField
										v-else-if="cf.fieldtype === 'Link' && cf.options"
										:modelValue="String(activeChildRowObj[cf.fieldname] ?? '')"
										:doctype="cf.options"
										:disabled="!canEditChildTable(activeChildRow.ct) || cf.read_only"
										@update:modelValue="activeChildRowObj[cf.fieldname] = $event"
									/>

									<textarea
										v-else-if="['Small Text', 'Text', 'Long Text', 'Text Editor'].includes(cf.fieldtype)"
										v-model="activeChildRowObj[cf.fieldname]"
										rows="4"
										:disabled="!canEditChildTable(activeChildRow.ct) || cf.read_only"
										class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
									/>

									<input
										v-else
										v-model="activeChildRowObj[cf.fieldname]"
										:type="inputTypeFor(cf)"
										step="any"
										:disabled="!canEditChildTable(activeChildRow.ct) || cf.read_only"
										class="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 disabled:bg-gray-100"
									/>
								</div>
							</div>

							<div v-if="canEditChildTable(activeChildRow.ct)" class="pt-1">
								<Button
									variant="subtle"
									theme="red"
									size="md"
									class="w-full"
									@click="deleteActiveChildRow"
								>
									<template #prefix>
										<FeatherIcon name="trash-2" class="h-4 w-4" />
									</template>
									Remove Row
								</Button>
							</div>
						</div>
					</ion-content>
				</template>
			</ion-modal>

			<!-- Camera Barcode Scanner Sheet -->
			<ion-modal
				ref="cameraModalRef"
				class="cc-sheet-modal"
				:is-open="cameraModalOpen"
				:initial-breakpoint="0.65"
				:breakpoints="[0, 0.65, 0.85]"
				@didDismiss="stopCameraScanner"
			>
				<ion-header class="ion-no-border">
					<div class="bg-white border-b border-gray-200 px-4 pt-5 pb-3 flex items-center justify-between">
						<div>
							<h2 class="text-base font-bold text-gray-900">Scan Barcode / QR</h2>
							<p class="text-xs text-gray-500">Point camera at file barcode or Matter/Case QR</p>
						</div>
						<button
							type="button"
							class="p-1.5 rounded-lg text-gray-500 hover:bg-gray-100"
							aria-label="Close"
							@click="closeCameraScanner"
						>
							<FeatherIcon name="x" class="h-5 w-5" />
						</button>
					</div>
				</ion-header>

				<ion-content class="ion-padding" style="--background: #0f172a;">
					<div class="space-y-3">
						<div class="relative rounded-xl overflow-hidden bg-black aspect-video">
							<video
								ref="cameraVideoEl"
								playsinline
								autoplay
								muted
								class="w-full h-full object-cover"
							/>
							<div class="absolute inset-0 flex items-center justify-center pointer-events-none">
								<div class="w-3/4 h-24 border-2 border-blue-400 rounded-lg" />
							</div>
						</div>
						<p v-if="cameraError" class="text-xs text-amber-300 text-center">
							{{ cameraError }}
						</p>
						<Button variant="subtle" theme="red" class="w-full" @click="closeCameraScanner">
							Stop Camera
						</Button>
					</div>
				</ion-content>
			</ion-modal>

			<!-- Send a Raven Bottom Sheet -->
			<SendRavenModal
				v-if="docName && ravenInstalled"
				:isOpen="ravenOpen"
				:doctype="doctype"
				:docName="docName"
				@close="ravenOpen = false"
			/>
		</template>
	</BaseLayout>
</template>

<script setup>
import { ref, reactive, computed, watch, inject, onMounted, onBeforeUnmount, nextTick } from "vue"
import { useRoute, useRouter } from "vue-router"
import { IonModal, IonHeader, IonContent } from "@ionic/vue"
import { call, toast } from "@/utils/frappe"
import BaseLayout from "@/components/BaseLayout.vue"
import LinkField from "@/components/LinkField.vue"
import StatusBadge from "@/components/StatusBadge.vue"
import SendRavenModal from "@/components/SendRavenModal.vue"
import { formatDisplayValue } from "@/utils/format"

const route = useRoute()
const router = useRouter()
const boot = inject("$boot")
const ravenInstalled = computed(() => Boolean(boot?.data?.raven_installed))

const doctype = computed(() => String(route.params.doctype || ""))
const docName = computed(() => (route.params.name ? String(route.params.name) : null))
const headerTitle = computed(() =>
	docName.value ? `${doctype.value}: ${docName.value}` : `New ${doctype.value}`
)

const meta = ref(null)
const form = reactive({})
const childTables = reactive({})
const dirtyRichFields = reactive(new Set())
const loading = ref(true)
const saving = ref(false)
const actionBusy = ref(false)
const errorMessage = ref("")
const billingInfo = ref(null)
const selectedLinkedTemplate = ref("")
const uninvoicedServices = ref([])
const connectionsOpen = ref(false)
const connectionsLoading = ref(false)
const connectionsLoaded = ref(false)
const connectedRecords = ref([])
const ravenOpen = ref(false)
const activeChildRow = ref(null)
const childRowModalRef = ref(null)
const activeTabId = ref("")
const scanLoading = ref(false)
const pendingMatterCases = ref(null)
const cameraModalOpen = ref(false)
const cameraModalRef = ref(null)
const cameraVideoEl = ref(null)
const cameraTargetField = ref("")
const cameraError = ref("")
let cameraStream = null
let cameraTimer = null

const linkedTemplates = computed(() => meta.value?.linked_templates || [])
const hasConnections = computed(() => Boolean(meta.value?.has_connections))

async function openConnectionsSheet() {
	connectionsOpen.value = true
	if (connectionsLoaded.value || !docName.value) return
	connectionsLoading.value = true
	try {
		const res = await call("casecentral.pwa.get_doc_connections", {
			doctype: doctype.value,
			name: docName.value,
		})
		connectedRecords.value = Array.isArray(res) ? res : []
		connectionsLoaded.value = true
	} catch (_) {
		connectedRecords.value = []
	} finally {
		connectionsLoading.value = false
	}
}

const totalConnectedCount = computed(() =>
	connectedRecords.value.reduce((sum, c) => sum + Number(c.count ?? c.items?.length ?? 0), 0)
)

const groupedConnections = computed(() => {
	const groups = new Map()
	for (const conn of connectedRecords.value) {
		const g = conn.group || "Connections"
		if (!groups.has(g)) {
			groups.set(g, { group: g, links: [], totalCount: 0 })
		}
		const bucket = groups.get(g)
		bucket.links.push(conn)
		bucket.totalCount += Number(conn.count ?? conn.items?.length ?? 0)
	}
	// Show groups that have linked records first, preserving order within each tier
	return Array.from(groups.values()).sort((a, b) => {
		if (a.totalCount > 0 && b.totalCount === 0) return -1
		if (a.totalCount === 0 && b.totalCount > 0) return 1
		return 0
	})
})

function openConnectedDoc(targetDoctype, targetName) {
	connectionsOpen.value = false
	router.push({ name: "DocFormEdit", params: { doctype: targetDoctype, name: targetName } })
}

function createConnectedDoc(targetDoctype, fieldname) {
	connectionsOpen.value = false
	openNewWithDefaults(targetDoctype, { [fieldname]: docName.value })
}

const childTableMap = computed(() => {
	const map = {}
	for (const ct of meta.value?.child_tables || []) {
		map[ct.fieldname] = ct
	}
	return map
})

const visibleTabs = computed(() => {
	if (!meta.value?.fields) return []

	const rawTabs = []
	let currentTab = {
		id: "__details__",
		label: "Details",
		depends_on: "",
		items: [],
	}
	let secDep = ""

	for (const df of meta.value.fields) {
		if (df.fieldtype === "Column Break") continue
		if (df.fieldtype === "Tab Break") {
			if (currentTab.items.length) rawTabs.push(currentTab)
			currentTab = {
				id: df.fieldname || `tab_${rawTabs.length}`,
				label: df.label || "Details",
				depends_on: df.depends_on || "",
				items: [],
			}
			secDep = ""
			continue
		}
		if (df.fieldtype === "Section Break") {
			secDep = df.depends_on || ""
			currentTab.items.push({ ...df, _secDep: "", _isSection: true })
			continue
		}
		const ct = df.fieldtype === "Table" ? childTableMap.value[df.fieldname] : null
		currentTab.items.push({ ...df, _secDep: secDep, _childTable: ct, _isSection: false })
	}
	if (currentTab.items.length) rawTabs.push(currentTab)

	const out = []
	for (const tab of rawTabs) {
		if (!evalDependsOn(tab.depends_on)) continue
		const visibleItems = []
		let pendingSection = null
		let rowCount = 0

		for (const item of tab.items) {
			if (item._isSection) {
				pendingSection = evalDependsOn(item.depends_on) && item.label ? item : null
				continue
			}
			const visible =
				item.fieldtype === "Table"
					? Boolean(item._childTable) && evalDependsOn(item._secDep) && evalDependsOn(item._childTable.depends_on)
					: evalDependsOn(item._secDep) && evalDependsOn(item.depends_on)
			if (!visible) continue

			if (item.fieldtype === "Table") {
				rowCount += (childTables[item.fieldname] || []).length
			}
			if (pendingSection) {
				visibleItems.push(pendingSection)
				pendingSection = null
			}
			visibleItems.push(item)
		}

		if (visibleItems.length) {
			out.push({
				id: tab.id,
				label: tab.label,
				fields: visibleItems,
				rowCount,
			})
		}
	}
	return out
})

const activeTabFields = computed(() => {
	if (!visibleTabs.value.length) return []
	const found = visibleTabs.value.find((t) => t.id === activeTabId.value)
	return (found || visibleTabs.value[0]).fields
})

watch(
	visibleTabs,
	(tabs) => {
		if (!tabs.length) {
			activeTabId.value = ""
		} else if (!tabs.some((t) => t.id === activeTabId.value)) {
			activeTabId.value = tabs[0].id
		}
	},
	{ immediate: true }
)

const activeChildRowObj = computed(() => {
	if (!activeChildRow.value) return null
	const rows = childTables[activeChildRow.value.ct.fieldname] || []
	return rows[activeChildRow.value.rIdx] || null
})

const activeChildFields = computed(() => {
	if (!activeChildRow.value) return []
	const ct = activeChildRow.value.ct
	return (ct.all_fields && ct.all_fields.length) ? ct.all_fields : (ct.columns || [])
})

function openChildRowSheet(ct, rIdx) {
	activeChildRow.value = { ct, rIdx }
}

function closeChildRowSheet() {
	childRowModalRef.value?.$el?.dismiss?.()
	activeChildRow.value = null
}

function addChildRowAndOpen(ct) {
	addChildRow(ct.fieldname)
	const idx = (childTables[ct.fieldname]?.length || 1) - 1
	openChildRowSheet(ct, idx)
}

function deleteActiveChildRow() {
	if (!activeChildRow.value) return
	const { ct, rIdx } = activeChildRow.value
	removeChildRow(ct.fieldname, rIdx)
	closeChildRowSheet()
}

function childRowHeadline(ct, row, rIdx) {
	const cols = ct.columns || []
	for (const c of cols) {
		const v = row?.[c.fieldname]
		if (v !== undefined && v !== null && String(v).trim() !== "") {
			return formatDisplayValue(v, c.fieldtype)
		}
	}
	return `${ct.label} #${rIdx + 1}`
}

function childRowSummary(ct, row) {
	const cols = ct.columns || []
	let skippedHeadline = false
	const out = []
	for (const c of cols) {
		const v = row?.[c.fieldname]
		if (v === undefined || v === null || String(v).trim() === "") continue
		if (!skippedHeadline) {
			skippedHeadline = true
			continue
		}
		out.push({ label: c.label, value: formatDisplayValue(v, c.fieldtype) })
		if (out.length >= 3) break
	}
	return out
}

const canSubmit = computed(
	() =>
		Boolean(
			docName.value &&
				meta.value?.is_submittable &&
				form.docstatus === 0 &&
				meta.value?.can_submit
		)
)

const canCancel = computed(
	() =>
		Boolean(
			docName.value &&
				meta.value?.is_submittable &&
				form.docstatus === 1 &&
				meta.value?.can_cancel
		)
)

const canSave = computed(() => {
	if (!meta.value) return false
	if (doctype.value === "Legal Service Entry" && form.invoiced) return false
	if (!meta.value.can_write && docName.value) return false
	const hasAllowOnSubmit =
		(meta.value.fields || []).some((f) => f.allow_on_submit) ||
		(meta.value.child_tables || []).some((ct) => ct.allow_on_submit)
	return (
		!meta.value.is_submittable ||
		!docName.value ||
		form.docstatus === 0 ||
		(form.docstatus === 1 && hasAllowOnSubmit)
	)
})

function evalDependsOn(expr) {
	if (!expr || !String(expr).trim()) return true
	const s = String(expr).trim()
	const inList = (list, item) => Array.isArray(list) && list.includes(item)
	try {
		if (s.startsWith("eval:")) {
			const fn = new Function("doc", "in_list", `return Boolean(${s.slice(5)});`)
			return fn(form, inList)
		}
		return Boolean(form[s])
	} catch (_) {
		return true
	}
}

function isFieldVisible(df) {
	return evalDependsOn(df._secDep) && evalDependsOn(df.depends_on)
}

function isFieldReadOnly(df) {
	const lockedBySubmit =
		meta.value?.is_submittable &&
		docName.value &&
		(form.docstatus === 2 || (form.docstatus === 1 && !df.allow_on_submit))
	if (df.read_only || lockedBySubmit) return true
	if (df.read_only_depends_on && evalDependsOn(df.read_only_depends_on)) return true
	return false
}

function canEditChildTable(ct) {
	if (!meta.value?.can_write || ct.read_only) return false
	if (ct.read_only_depends_on && evalDependsOn(ct.read_only_depends_on)) return false
	if (!meta.value.is_submittable || !docName.value || (form.docstatus || 0) === 0) return true
	return form.docstatus === 1 && Boolean(ct.allow_on_submit)
}

function selectOptions(df) {
	return String(df.options || "").split("\n")
}

function inputTypeFor(df) {
	if (df.fieldtype === "Date") return "date"
	if (df.fieldtype === "Time") return "time"
	if (["Int", "Float", "Currency", "Percent"].includes(df.fieldtype)) return "number"
	return "text"
}

function toDatetimeLocal(v) {
	if (!v) return ""
	const s = String(v).trim().replace(" ", "T")
	return s.length >= 16 ? s.slice(0, 16) : s
}

function fromDatetimeLocal(v) {
	if (!v) return ""
	const s = String(v).trim().replace("T", " ")
	return s.length === 16 ? `${s}:00` : s
}

function getDynamicLinkFilter(fieldname) {
	const dt = doctype.value
	if (dt === "File Movement") {
		if (fieldname === "receiver" && form.giver) return { filters: { name: ["!=", form.giver] } }
		if (fieldname === "giver" && form.receiver) return { filters: { name: ["!=", form.receiver] } }
	} else if (dt === "Case") {
		if ((fieldname === "nature_of_case" || fieldname === "court") && form.service) {
			return { filters: { service: form.service } }
		}
		if (fieldname === "case_type") return { filters: { court: form.court || "" } }
		if (fieldname === "case_stage" && form.service) {
			return { customMethod: "casecentral.pwa.get_case_stages_for_service", args: { service: form.service } }
		}
	} else if (dt === "Matter") {
		if (fieldname === "service_type" && form.matter_type) return { filters: { matter_type: form.matter_type } }
		if (fieldname === "service" && form.service_type) return { filters: { service_type: form.service_type } }
	} else if (dt === "Customer Appointment") {
		if (fieldname === "customer") return { filters: { disabled: 0 } }
		if ((fieldname === "matter" || fieldname === "case") && form.customer) return { filters: { customer: form.customer } }
	} else if (dt === "Caveat") {
		if (fieldname === "matter") return { filters: { service_type: "Caveats" } }
	} else if (dt === "Legal Service Entry") {
		if ((fieldname === "case" || fieldname === "task") && form.matter) return { filters: { matter: form.matter } }
	} else if (dt === "Payment Entry") {
		if (fieldname === "custom_matter" && form.party) return { filters: { customer: form.party } }
	}
	return null
}

function onFieldChange(df, value) {
	form[df.fieldname] = value

	if (doctype.value === "File Movement" && ["giver", "receiver"].includes(df.fieldname)) {
		if (form.giver && form.receiver && form.giver === form.receiver) {
			toast.error("Giver and Receiver cannot be the same Employee")
			form.receiver = ""
		}
	} else if (doctype.value === "Case") {
		if (df.fieldname === "court" && form.case_type) form.case_type = ""
		if (["petitioner", "respondent"].includes(df.fieldname) && form.petitioner && form.respondent) {
			form.case_title = `${form.petitioner} V/s ${form.respondent}`
		}
	} else if (doctype.value === "Caveat") {
		if (["petitioner", "respondent"].includes(df.fieldname) && form.petitioner && form.respondent) {
			form.caveat_title = `${form.petitioner} V/s ${form.respondent}`
		}
		if (df.fieldname === "filing_date" && value) {
			const d = new Date(`${value}T00:00:00`)
			d.setDate(d.getDate() + 90)
			form.expiry_date = d.toISOString().slice(0, 10)
		}
	}
}

function onTextFieldInput(df, value) {
	if (df.fieldtype === "Text Editor") {
		dirtyRichFields.add(df.fieldname)
	}
	onFieldChange(df, value)
}

async function onLinkSelected(df, val) {
	if (!val || !meta.value?.fields) return
	const targets = meta.value.fields.filter(
		(f) => f.fetch_from && String(f.fetch_from).startsWith(`${df.fieldname}.`)
	)
	if (!targets.length || !df.options) return
	try {
		const remoteFields = targets.map((t) => String(t.fetch_from).split(".", 2)[1])
		const res = await call("frappe.client.get_value", {
			doctype: df.options,
			filters: val,
			fieldname: remoteFields,
		})
		if (res) {
			for (const t of targets) {
				const remote = String(t.fetch_from).split(".", 2)[1]
				if (res[remote] !== undefined && res[remote] !== null) {
					form[t.fieldname] = res[remote]
				}
			}
		}
	} catch (_) {}
}

async function uploadAttachment(df, event) {
	const file = event.target.files?.[0]
	if (!file) return
	try {
		const fd = new FormData()
		fd.append("file", file)
		fd.append("is_private", "1")
		const res = await fetch("/api/method/upload_file", {
			method: "POST",
			headers: { "X-Frappe-CSRF-Token": window.csrf_token || "" },
			credentials: "same-origin",
			body: fd,
		})
		const data = await res.json()
		if (!res.ok || !data?.message?.file_url) throw new Error("Upload failed")
		form[df.fieldname] = data.message.file_url
		toast.success("File uploaded")
	} catch (err) {
		toast.error(err?.message || "Upload failed")
	}
}

function addChildRow(fieldname) {
	if (!childTables[fieldname]) childTables[fieldname] = []
	const newRow = {}
	if (doctype.value === "Case" && fieldname === "case_history" && childTables[fieldname].length) {
		const prev = childTables[fieldname][childTables[fieldname].length - 1]
		if (prev.judge) newRow.judge = prev.judge
		if (prev.hearing_date) newRow.business_on_date = prev.hearing_date
		if (prev.purpose_of_hearing) newRow.purpose_of_hearing = prev.purpose_of_hearing
	}
	childTables[fieldname].push(newRow)
}

function addFileMovementRow(rowObj, rawCode) {
	const isIncoming = Boolean((form.docstatus || 0) === 1 && form.has_incoming)
	const targetTable = isIncoming ? "incoming_files" : "outgoing_files"
	if (!childTables[targetTable]) childTables[targetTable] = []

	const tCase = String(rowObj.case || "").trim().toLowerCase()
	const tBc = String(rowObj.barcode || rawCode || "").trim().toLowerCase()
	const tMatter = String(rowObj.matter || "").trim().toLowerCase()

	const exists = childTables[targetTable].some((r) => {
		const rCase = String(r.case || "").trim().toLowerCase()
		const rBc = String(r.barcode || "").trim().toLowerCase()
		const rMatter = String(r.matter || "").trim().toLowerCase()
		if (tCase && rCase && tCase === rCase) return true
		if (tBc && rBc && tBc === rBc) return true
		if (tCase && rBc && tCase === rBc) return true
		if (tBc && rCase && tBc === rCase) return true
		if (!tCase && !tBc && !rCase && !rBc && tMatter && rMatter && tMatter === rMatter) return true
		return false
	})

	if (exists) {
		toast.info(`Already in ${isIncoming ? "Incoming" : "Outgoing"} Files`)
		return
	}

	childTables[targetTable].push({
		matter: rowObj.matter || "",
		case: rowObj.case || "",
		barcode: rowObj.barcode || rawCode || "",
	})
	toast.success(
		`Added ${rowObj.case || rowObj.matter || rawCode} to ${isIncoming ? "Incoming" : "Outgoing"} Files`
	)
}

async function handleBarcodeScan(fieldname, rawCode) {
	const code = String(rawCode || "").trim()
	if (!code) return

	if (doctype.value !== "File Movement") {
		form[fieldname] = code
		toast.success(`Scanned: ${code}`)
		return
	}

	scanLoading.value = true
	pendingMatterCases.value = null
	try {
		const res = await call("casecentral.pwa.file_movement_pwa_action", {
			name: docName.value || "",
			action: "scan",
			items: code,
		})
		if (!res || res.type === "not_found") {
			toast.error(`No Matter or Case found for: ${code}`)
			return
		}
		const isIncoming = Boolean((form.docstatus || 0) === 1 && form.has_incoming)
		if (!isIncoming && res.taken_away) {
			const info = res.taken_away_info ? ` (${res.taken_away_info})` : ""
			if (!window.confirm(`Warning: This file is already Taken Away${info}. Add anyway?`)) {
				return
			}
		}

		if (res.type === "matter" && Array.isArray(res.cases) && res.cases.length > 1) {
			pendingMatterCases.value = {
				fieldname,
				matter: res.matter || code,
				barcode: res.barcode || code,
				cases: res.cases,
			}
			form[fieldname] = ""
			return
		}

		if (res.type === "matter" && Array.isArray(res.cases) && res.cases.length === 1) {
			const c = res.cases[0]
			addFileMovementRow(
				{ matter: res.matter || c.matter, case: c.case || c.name, barcode: c.barcode || res.barcode || code },
				code
			)
			form[fieldname] = ""
			return
		}

		addFileMovementRow(
			{ matter: res.matter || "", case: res.case_name || "", barcode: res.barcode || code },
			code
		)
		form[fieldname] = ""
	} catch (err) {
		toast.error(err?.message || "Scan lookup failed")
	} finally {
		scanLoading.value = false
	}
}

function pickMatterCase(c) {
	if (!pendingMatterCases.value) return
	const p = pendingMatterCases.value
	addFileMovementRow(
		{ matter: p.matter || c.matter, case: c.case || c.name, barcode: c.barcode || p.barcode },
		p.barcode
	)
	pendingMatterCases.value = null
}

function pickAllMatterCases() {
	if (!pendingMatterCases.value) return
	const p = pendingMatterCases.value
	for (const c of p.cases) {
		addFileMovementRow(
			{ matter: p.matter || c.matter, case: c.case || c.name, barcode: c.barcode || p.barcode },
			p.barcode
		)
	}
	pendingMatterCases.value = null
}

function stopCameraScanner() {
	cameraModalOpen.value = false
	if (cameraTimer) {
		clearInterval(cameraTimer)
		cameraTimer = null
	}
	if (cameraStream) {
		cameraStream.getTracks().forEach((t) => t.stop())
		cameraStream = null
	}
}

function closeCameraScanner() {
	cameraModalRef.value?.$el?.dismiss?.()
	stopCameraScanner()
}

async function openCameraScanner(fieldname) {
	stopCameraScanner()
	cameraTargetField.value = fieldname
	cameraError.value = ""

	if (!navigator.mediaDevices?.getUserMedia) {
		toast.error("Camera scanning requires HTTPS and camera permission")
		return
	}
	if (!("BarcodeDetector" in window)) {
		toast.info("Live barcode camera is not supported in this browser. Enter Case/Matter ID manually.")
		return
	}

	cameraModalOpen.value = true
	await nextTick()
	try {
		cameraStream = await navigator.mediaDevices.getUserMedia({
			video: { facingMode: { ideal: "environment" } },
		})
		if (cameraVideoEl.value) {
			cameraVideoEl.value.srcObject = cameraStream
			await cameraVideoEl.value.play()
		}
		const detector = new window.BarcodeDetector({
			formats: ["qr_code", "code_128", "code_39", "ean_13", "ean_8", "upc_a", "upc_e", "data_matrix"],
		})
		cameraTimer = setInterval(async () => {
			if (!cameraVideoEl.value || cameraVideoEl.value.readyState < 2) return
			try {
				const codes = await detector.detect(cameraVideoEl.value)
				if (codes?.length && codes[0].rawValue) {
					const val = codes[0].rawValue.trim()
					const targetFn = cameraTargetField.value
					closeCameraScanner()
					handleBarcodeScan(targetFn, val)
				}
			} catch (_) {}
		}, 350)
	} catch (err) {
		cameraError.value = err?.message || "Unable to access camera"
	}
}

onBeforeUnmount(stopCameraScanner)

function removeChildRow(fieldname, idx) {
	childTables[fieldname]?.splice(idx, 1)
}

async function loadForm() {
	if (!doctype.value) return
	loading.value = true
	errorMessage.value = ""
	billingInfo.value = null
	uninvoicedServices.value = []
	connectedRecords.value = []
	connectionsLoaded.value = false
	connectionsOpen.value = false
	activeTabId.value = ""
	dirtyRichFields.clear()
	for (const k of Object.keys(form)) delete form[k]
	for (const k of Object.keys(childTables)) delete childTables[k]

	try {
		const res = await call("casecentral.pwa.get_doctype_meta_and_doc", {
			doctype: doctype.value,
			name: docName.value,
		})
		meta.value = res
		const doc = res?.doc || {}

		let queryDefaults = {}
		if (!docName.value && route.query.defaults) {
			try {
				queryDefaults = JSON.parse(String(route.query.defaults))
			} catch (_) {}
		}

		const todayStr = new Date().toISOString().slice(0, 10)
		form.docstatus = doc.docstatus || 0
		for (const df of res?.fields || []) {
			if (["Section Break", "Column Break", "Tab Break", "Table"].includes(df.fieldtype)) continue
			let val = doc[df.fieldname]
			if (val === undefined || val === null || val === "") {
				if (queryDefaults[df.fieldname] !== undefined) {
					val = queryDefaults[df.fieldname]
				} else if (df.default === "Today") {
					val = todayStr
				} else if (df.default === "Now") {
					val = df.fieldtype === "Date" ? todayStr : new Date().toISOString().slice(0, 19).replace("T", " ")
				} else {
					val = df.default ?? ""
				}
			}
			form[df.fieldname] = val
		}

		for (const ct of res?.child_tables || []) {
			childTables[ct.fieldname] = (ct.rows || []).map((r) => ({ ...r }))
		}

		if (res?.linked_templates?.length) {
			selectedLinkedTemplate.value = res.linked_templates[0].name
		}

		if (doctype.value === "Matter" && docName.value) {
			call("casecentral.pwa.get_matter_billing_info", { matter: docName.value })
				.then((info) => {
					billingInfo.value = info
				})
				.catch(() => {})
		}
	} catch (err) {
		errorMessage.value = err?.message || `Unable to load ${doctype.value}`
	} finally {
		loading.value = false
	}
}

async function saveDoc() {
	saving.value = true
	try {
		const payload = docName.value ? { name: docName.value } : {}
		for (const df of meta.value?.fields || []) {
			if (["Section Break", "Column Break", "Tab Break", "Table"].includes(df.fieldtype)) continue
			if (isFieldReadOnly(df)) continue
			if (docName.value && df.fieldtype === "Text Editor" && !dirtyRichFields.has(df.fieldname)) {
				continue
			}
			payload[df.fieldname] = form[df.fieldname]
		}
		for (const ct of meta.value?.child_tables || []) {
			if (canEditChildTable(ct)) {
				payload[ct.fieldname] = childTables[ct.fieldname] || []
			}
		}

		const saved = await call("casecentral.pwa.save_pwa_doc", {
			doctype: doctype.value,
			doc_data: payload,
		})
		toast.success(`${doctype.value} ${saved.name} saved`)
		if (!docName.value && saved?.name) {
			router.replace({ name: "DocFormEdit", params: { doctype: doctype.value, name: saved.name } })
		} else {
			await loadForm()
		}
	} catch (err) {
		toast.error(err?.message || "Failed to save")
	} finally {
		saving.value = false
	}
}

async function submitOrCancel(action) {
	actionBusy.value = true
	try {
		await call("casecentral.pwa.submit_or_cancel_pwa_doc", {
			doctype: doctype.value,
			name: docName.value,
			action,
		})
		toast.success(`${doctype.value} ${action === "submit" ? "submitted" : "cancelled"}`)
		await loadForm()
	} catch (err) {
		toast.error(err?.message || `Failed to ${action}`)
	} finally {
		actionBusy.value = false
	}
}

async function runFmAction(action) {
	try {
		await call("casecentral.pwa.file_movement_pwa_action", { name: docName.value, action })
		toast.success("File Movement updated")
		await loadForm()
	} catch (err) {
		toast.error(err?.message || "Action failed")
	}
}

async function createTemplateDoctype() {
	try {
		const dtName = await call(
			"casecentral.legal_documents.doctype.legal_templates.legal_templates.generate_new_doctype",
			{ legal_template_name: docName.value }
		)
		if (dtName) {
			toast.success(`DocType "${dtName}" created`)
			await loadForm()
		}
	} catch (err) {
		toast.error(err?.message || "Failed to create DocType")
	}
}

async function createPostalOrders() {
	try {
		await call("casecentral.legal_documents.doctype.postal_order.postal_order.create_postal_orders", {
			doctype: "Legal Notice",
			docname: docName.value,
		})
		toast.success("Postal Orders created")
	} catch (err) {
		toast.error(err?.message || "Failed to create Postal Orders")
	}
}

async function startAppointmentTimesheet() {
	try {
		const ts = await call(
			"casecentral.case_central.doctype.customer_appointment.customer_appointment.make_timesheet",
			{ source_name: docName.value }
		)
		if (ts?.doctype === "Timesheet") {
			openNewWithDefaults("Timesheet", {
				appointment: ts.appointment || docName.value,
				customer: ts.customer || "",
				employee: ts.employee || "",
				company: ts.company || "",
			})
		}
	} catch (err) {
		toast.error(err?.message || "Could not create Timesheet")
	}
}

async function cancelAppointment() {
	try {
		await call(
			"casecentral.case_central.doctype.customer_appointment.customer_appointment.update_status",
			{ appointment_id: docName.value, status: "Cancelled" }
		)
		toast.success("Appointment cancelled")
		await loadForm()
	} catch (err) {
		toast.error(err?.message || "Failed to cancel appointment")
	}
}

async function fetchBookByIsbn() {
	const isbn = String(form.isbn || "").trim()
	if (!isbn) {
		toast.error("Enter ISBN first")
		return
	}
	try {
		const details = await call("casecentral.case_central.doctype.book.book.fetch_book_details", { isbn })
		if (details) {
			for (const [k, v] of Object.entries(details)) {
				form[k] = v
			}
			toast.success("Book details fetched")
		}
	} catch (err) {
		toast.error(err?.message || "ISBN lookup failed")
	}
}

async function loadUninvoicedServices() {
	if (!form.matter) {
		toast.error("Select Matter first")
		return
	}
	try {
		const items = await call("casecentral.pwa.get_uninvoced_services_for_invoice", {
			matter: form.matter,
		})
		if (!items?.length) {
			toast.info(`No uninvoiced Legal Service Entries for ${form.matter}`)
			return
		}
		uninvoicedServices.value = items.map((it) => ({ ...it, _selected: true }))
	} catch (err) {
		toast.error(err?.message || "Failed to fetch services")
	}
}

async function addSelectedServicesToInvoice() {
	const chosen = uninvoicedServices.value.filter((x) => x._selected)
	if (!chosen.length) {
		toast.error("Select at least one service")
		return
	}
	try {
		const res = await call("casecentral.pwa.add_legal_services_to_invoice", {
			invoice_name: docName.value || "",
			matter: form.matter,
			checked_values: JSON.stringify(chosen),
		})
		toast.success("Legal Services added to Sales Invoice")
		uninvoicedServices.value = []
		if (res?.name) {
			router.replace({ name: "DocFormEdit", params: { doctype: "Sales Invoice", name: res.name } })
		}
	} catch (err) {
		toast.error(err?.message || "Failed to add services")
	}
}

function generateLinkedDocx() {
	const tpl = selectedLinkedTemplate.value || linkedTemplates.value[0]?.name
	if (!tpl) return
	const url =
		`/api/method/casecentral.legal_documents.doctype.legal_templates.legal_templates.generate_document` +
		`?doctype=${encodeURIComponent(doctype.value)}` +
		`&docname=${encodeURIComponent(docName.value)}` +
		`&legal_template_name=${encodeURIComponent(tpl)}`
	window.open(url, "_blank", "noopener")
}

function openNewWithDefaults(targetDoctype, defaults) {
	router.push({
		name: "DocFormNew",
		params: { doctype: targetDoctype },
		query: { defaults: JSON.stringify(defaults) },
	})
}

watch([doctype, docName], loadForm)
onMounted(loadForm)
</script>
