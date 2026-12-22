(function () {

    const shell = document.body.dataset.dashboardShell;

    const sidebar = document.querySelector("[data-dashboard-sidebar]");

    if (!shell || !sidebar) {
        return;
    }

    let busy = false;
    const navigationProgress = document.createElement("div");

    navigationProgress.className = "dashboard-navigation-progress";

    navigationProgress.setAttribute("role", "progressbar");

    navigationProgress.setAttribute(
        "aria-label",
        "Loading page"
    );

    navigationProgress.hidden = true;

    document.body.appendChild(navigationProgress);

    let navigationController = null;

    let currentEntryId = null;

    let entryCounter = 0;

    const entryPrefix = Date.now() + "-" + Math.random();

    const scrollPositions = new Map();


    function createHistoryState() {

        return {

            agrisetuPartial: true,

            agrisetuEntry: entryPrefix + "-" + (++entryCounter)

        };

    }


    function rememberScroll() {

        if (!currentEntryId) return;

        scrollPositions.set(currentEntryId, {

            x: window.scrollX,

            y: window.scrollY

        });

    }


    function fullNavigate(url, pushHistory = true) {

        if (navigationController) {

            navigationController.abort();

        }

        history.scrollRestoration = "auto";

        if (pushHistory) {

            window.location.assign(url);

        } else {

            window.location.replace(url);

        }

    }

    function getContent() {

        return document.getElementById("dashboardContent");

    }
    function isContentJson(script) {

        return (

            script.type.trim().toLowerCase() === "application/json" &&

            !script.hasAttribute("src") &&

            Boolean(script.closest("#dashboardContent"))

        );

    }

    function isReady(doc) {

        const content = doc.getElementById("dashboardContent");

        const pageScripts = doc.getElementById("dashboardPageScripts");

        return Boolean(

            content &&

            pageScripts &&

            content.dataset.partialReady?.trim() === "true" &&

            !Array.from(content.querySelectorAll("script"))
                .some(script => !isContentJson(script)) &&

            !pageScripts.querySelector("script") &&

            !doc.head.querySelector("script")

        );



    }

    function scriptSignature(doc) {

        return JSON.stringify(

            Array.from(doc.scripts)

                .filter(script => !isContentJson(script))

                .map(script => [

                    script.getAttribute("src"),

                    script.getAttribute("type"),

                    script.textContent.trim()

                ])

        );

    }

    function getStyles(doc, baseUrl) {

        return Array.from(
            doc.head.querySelectorAll('link[rel="stylesheet"]')
        ).map(link => ({

            link: link,

            shared: link.hasAttribute("data-dashboard-shared-style"),

            url: new URL(
                link.getAttribute("href"),
                baseUrl
            ).href

        }));

    }

    async function prepareStyles(nextDocument, url) {

        const currentStyles = getStyles(
            document,
            document.baseURI
        );

        const nextStyles = getStyles(
            nextDocument,
            url
        );
        const currentShared = currentStyles
            .filter(item => item.shared)
            .map(item => item.url);

        const nextShared = nextStyles
            .filter(item => item.shared)
            .map(item => item.url);

        if (
            currentShared.length < 4 ||
            JSON.stringify(currentShared) !==
            JSON.stringify(nextShared)
        ) {

            throw new Error(
                "Shared dashboard styles do not match"
            );

        }

        const added = [];

        try {

            for (const item of nextStyles) {

                const exists = currentStyles.some(

                    current => current.url === item.url

                );

                if (exists) {
                    continue;
                }

                const link = document.importNode(item.link, true);

                link.href = item.url;

                added.push(link);

                await new Promise((resolve, reject) => {

                    const timeout = setTimeout(

                        () => reject(new Error("Stylesheet timeout")),

                        10000

                    );

                    link.onload = function () {

                        clearTimeout(timeout);

                        resolve();

                    };

                    link.onerror = function () {

                        clearTimeout(timeout);

                        reject(new Error("Stylesheet load failed"));

                    };

                    document.head.appendChild(link);

                });

            }

            return {

                added: added,

                remove: currentStyles.filter(

                    current =>

                        !current.shared &&

                        !nextStyles.some(
                            next => next.url === current.url
                        )

                )

            };

        } catch (error) {

            added.forEach(link => link.remove());

            throw error;

        }

    }

    function updateActiveLinks(nextDocument, url) {

        const activeUrls = Array.from(

            nextDocument.querySelectorAll(
                "[data-dashboard-sidebar] a.sidebar-link.active"
            )

        ).map(link =>

            new URL(link.getAttribute("href"), url).href

        );

        sidebar.querySelectorAll("a.sidebar-link").forEach(link => {

            const active = activeUrls.includes(link.href);

            link.classList.toggle("active", active);

            if (active) {

                link.setAttribute("aria-current", "page");

            } else {

                link.removeAttribute("aria-current");

            }

        });

    }

    async function navigate(

        url,

        pushHistory = true,

        restoreState = null

    ) {

        rememberScroll();

        if (busy || !isReady(document)) {

            fullNavigate(url, pushHistory);

            return;

        }

        busy = true;
        navigationProgress.hidden = false;

        const controller = new AbortController();

        navigationController = controller;

        const signal = controller.signal;

        const content = getContent();

        content.setAttribute("aria-busy", "true");

        let preparedStyles = null;

        let committed = false;


        try {

            const response = await fetch(url, {

                method: "GET",

                credentials: "same-origin",

                cache: "no-store",

                signal

            });

            if (

                !response.ok ||

                response.redirected ||

                !response.headers.get("content-type")
                    ?.includes("text/html")

            ) {

                throw new Error("Full navigation required");

            }

            const html = await response.text();

            if (signal.aborted) return;

            const nextDocument = new DOMParser().parseFromString(

                html,

                "text/html"

            );

            if (

                nextDocument.body.dataset.dashboardShell !== shell ||

                !isReady(nextDocument)

            ) {

                throw new Error("Unsupported dashboard page");

            }

            const nextContent = nextDocument.getElementById(

                "dashboardContent"

            );

            if (

                scriptSignature(document) !==

                scriptSignature(nextDocument)

            ) {

                throw new Error("Page-specific scripts required");

            }


            preparedStyles = await prepareStyles(

                nextDocument,

                response.url

            );

            if (signal.aborted) return;


            // Cleanup previous page

            document.dispatchEvent(

                new CustomEvent("agrisetu:page-unload")

            );


            // Replace page content

            content.replaceWith(

                document.importNode(nextContent, true)

            );

            committed = true;


            preparedStyles.remove.forEach(item => {

                item.link.remove();

            });

            document.title = nextDocument.title;

            updateActiveLinks(nextDocument, response.url);


            // Update browser history

            if (pushHistory) {

                const state = createHistoryState();

                history.pushState(

                    state,

                    "",

                    response.url

                );

                currentEntryId = state.agrisetuEntry;

            } else {

                currentEntryId = restoreState?.agrisetuEntry || null;

            }

            history.scrollRestoration = "manual";


            // Close mobile sidebar

            if (window.innerWidth < 992) {

                document.getElementById("sidebarOverlay")?.click();

            }


            // Initialize new page

            document.dispatchEvent(

                new CustomEvent("agrisetu:page-load")

            );


            // Restore previous scroll position

            const position = pushHistory

                ? null

                : scrollPositions.get(currentEntryId);

            window.scrollTo({

                left: position?.x || 0,

                top: position?.y || 0,

                behavior: "instant"

            });


        } catch (error) {

            if (!signal.aborted) {

                fullNavigate(url, pushHistory);

            }

        } finally {

            if (preparedStyles && !committed) {

                preparedStyles.added.forEach(link => {

                    link.remove();

                });

            }

            if (navigationController === controller) {

                navigationController = null;

                busy = false;

                navigationProgress.hidden = true;

                getContent()?.removeAttribute("aria-busy");

            }

        }

    }

    document.addEventListener("click", function (event) {

        if (event.defaultPrevented) return;

        if (!(event.target instanceof Element)) return;

        const link = event.target.closest("a[href]");

        if (!link) return;


        // Sidebar navigation

        const isSidebarLink =

            sidebar.contains(link) &&

            link.classList.contains("sidebar-link");


        // Internal page navigation

        const isInternalLink =

            Boolean(link.closest("#dashboardContent")) &&

            link.dataset.partialLink === "true";


        if (!isSidebarLink && !isInternalLink) {

            return;

        }


        // Keep normal browser behavior where required

        if (

            link.closest('[data-full-navigation="true"]') ||

            link.hasAttribute("download") ||

            link.hasAttribute("data-bs-toggle") ||

            link.hasAttribute("data-bs-dismiss") ||

            link.hasAttribute("data-bs-target") ||

            (link.target && link.target !== "_self") ||

            event.button !== 0 ||

            event.ctrlKey ||

            event.metaKey ||

            event.shiftKey ||

            event.altKey ||

            link.hash ||

            link.origin !== window.location.origin ||

            !isReady(document)

        ) {

            return;

        }

        event.preventDefault();

        navigate(link.href);

    });

    if (isReady(document)) {

        const state = createHistoryState();

        history.replaceState(

            {

                ...history.state,

                ...state

            },

            "",

            window.location.href

        );

        currentEntryId = state.agrisetuEntry;

        history.scrollRestoration = "manual";

    }


    window.addEventListener("popstate", function (event) {

        if (

            event.state?.agrisetuPartial &&

            event.state?.agrisetuEntry

        ) {

            navigate(

                window.location.href,

                false,

                event.state

            );

        } else {

            fullNavigate(window.location.href, false);

        }

    });

})();