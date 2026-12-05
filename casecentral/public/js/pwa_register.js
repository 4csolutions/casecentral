// Register Case Central PWA Service Worker & Web App Manifest in Desk
(function () {
	if (typeof window === "undefined") return;

	// Inject manifest link if not already present
	if (!document.querySelector('link[rel="manifest"]')) {
		const link = document.createElement("link");
		link.rel = "manifest";
		link.href = "/assets/casecentral/manifest.webmanifest";
		document.head.appendChild(link);
	}

	if (!document.querySelector('meta[name="theme-color"]')) {
		const meta = document.createElement("meta");
		meta.name = "theme-color";
		meta.content = "#0f172a";
		document.head.appendChild(meta);
	}

	if ("serviceWorker" in navigator) {
		window.addEventListener("load", function () {
			navigator.serviceWorker
				.register("/api/method/casecentral.pwa.service_worker", { scope: "/casecentral-app" })
				.catch(function () {
					// Silent catch so desk never shows an unhandled promise error
				});
		});
	}
})();
