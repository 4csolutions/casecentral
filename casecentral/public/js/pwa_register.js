// Register Case Central PWA Web App Manifest in Desk
(function () {
	if (typeof window === "undefined") return;

	if (!document.querySelector('link[rel="manifest"]')) {
		const link = document.createElement("link");
		link.rel = "manifest";
		link.href = "/assets/casecentral/frontend/manifest.webmanifest";
		document.head.appendChild(link);
	}

	if (!document.querySelector('meta[name="theme-color"]')) {
		const meta = document.createElement("meta");
		meta.name = "theme-color";
		meta.content = "#ffffff";
		document.head.appendChild(meta);
	}
})();
