const ISO_DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/
const ISO_DATETIME_RE = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}:\d{2})(?::\d{2})?/

export function formatDate(val) {
	if (val === null || val === undefined || val === "") return ""
	const s = String(val).trim()
	const dtMatch = s.match(ISO_DATETIME_RE)
	if (dtMatch) {
		return `${dtMatch[3]}-${dtMatch[2]}-${dtMatch[1]} ${dtMatch[4]}`
	}
	const dMatch = s.match(ISO_DATE_RE)
	if (dMatch) {
		return `${dMatch[3]}-${dMatch[2]}-${dMatch[1]}`
	}
	return s
}

export function formatDisplayValue(val, fieldtype) {
	if (val === null || val === undefined || val === "") return ""
	if (fieldtype === "Date" || fieldtype === "Datetime") {
		return formatDate(val)
	}
	const s = String(val).trim()
	if (ISO_DATE_RE.test(s) || ISO_DATETIME_RE.test(s)) {
		return formatDate(s)
	}
	return s
}
