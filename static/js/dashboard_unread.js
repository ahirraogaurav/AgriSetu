(function () {

    const NORMAL_INTERVAL = 30000;

    const MAX_INTERVAL = 300000;

    const REQUEST_TIMEOUT = 10000;


    function createPoller(config) {

        const badge = document.getElementById(config.badgeId);

        if (!badge) return;

        const url = badge.dataset[config.urlKey];

        if (!url) return;

        if (new URL(url, document.baseURI).origin !== location.origin) {
            return;
        }

        let timer = null;

        let requestController = null;

        let failures = 0;

        let pageActive = true;

        let queuedRefresh = false;


        function canPoll() {

            return pageActive &&

                document.visibilityState === "visible";

        }


        function stopTimer() {

            if (timer !== null) {

                clearTimeout(timer);

                timer = null;

            }

        }


        function schedule(delay = NORMAL_INTERVAL) {

            stopTimer();

            if (!canPoll()) return;

            timer = setTimeout(function () {

                timer = null;

                updateCount();

            }, delay);

        }


        function renderCount(count) {

            const label = count > 99

                ? "99+"

                : String(count);

            if (badge.textContent.trim() !== label) {

                badge.textContent = label;

            }

            badge.hidden = count === 0;

            if (config.totalId) {

                const total = document.getElementById(config.totalId);

                if (total) {

                    total.textContent = count;

                }

            }

        }


        async function updateCount() {

            if (!canPoll()) return;

            if (requestController) {

                queuedRefresh = true;

                return;

            }

            stopTimer();

            const controller = new AbortController();

            requestController = controller;

            const timeout = setTimeout(function () {

                controller.abort();

            }, REQUEST_TIMEOUT);


            try {

                const response = await fetch(url, {

                    credentials: "same-origin",

                    cache: "no-store",

                    signal: controller.signal

                });

                if (!response.ok || response.redirected) {

                    throw new Error("Unread count unavailable");

                }

                const contentType =

                    response.headers.get("content-type") || "";

                if (!contentType.includes("application/json")) {

                    throw new Error("Invalid response format");

                }

                const data = await response.json();

                const count = Number(data.unread_count);

                if (

                    data.status !== "success" ||

                    data.unread_count == null ||

                    !Number.isSafeInteger(count) ||

                    count < 0

                ) {

                    throw new Error("Invalid unread count");

                }

                if (controller.signal.aborted || !canPoll()) return;

                renderCount(count);

                failures = 0;

            } catch (error) {

                // Keep the last successful unread count.

                if (canPoll()) {

                    failures += 1;

                }

            } finally {

                clearTimeout(timeout);

                requestController = null;

                if (canPoll()) {

                    if (queuedRefresh) {

                        queuedRefresh = false;

                        schedule(0);

                    } else {

                        const delay = Math.min(

                            NORMAL_INTERVAL * Math.pow(2, failures),

                            MAX_INTERVAL

                        );

                        schedule(delay);

                    }

                }

            }

        }


        // Pause background requests

        function pausePolling() {

            stopTimer();

            queuedRefresh = false;

            if (requestController) {

                requestController.abort();

            }

        }


        // Refresh immediately when required

        function refreshNow() {

            if (!canPoll()) return;

            if (requestController) {

                queuedRefresh = true;

                return;

            }

            schedule(0);

        }


        // Browser tab visibility

        document.addEventListener(

            "visibilitychange",

            function () {

                if (canPoll()) {

                    refreshNow();

                } else {

                    pausePolling();

                }

            }

        );


        // Refresh after relevant actions

        if (config.refreshEvent) {

            document.addEventListener(

                config.refreshEvent,

                refreshNow

            );

        }


        // Stop requests when leaving page

        window.addEventListener("pagehide", function () {

            pageActive = false;

            pausePolling();

        });


        // Resume requests when restoring page

        window.addEventListener("pageshow", function (event) {

            pageActive = true;

            if (event.persisted) {

                refreshNow();

            }

        });


        // Initial counts are already rendered by Django.

        schedule();

    }


    function initializeUnreadPolling() {
            if (
        document.body.dataset.unreadAutoRefresh === "false"
    ) {

        return;

    }

        // Avoid duplicate initialization.

        if (document.documentElement.dataset.unreadPollingReady === "true") {

            return;

        }

        document.documentElement.dataset.unreadPollingReady = "true";


        // Community unread messages

        createPoller({

            badgeId: "sidebarUnreadCount",

            urlKey: "unreadUrl",

            totalId: "inboxUnreadTotal",

            refreshEvent: "community:messages-updated"

        });


        // Platform notifications

        createPoller({

            badgeId: "platformNotificationBadge",

            urlKey: "countUrl",

            refreshEvent: "agrisetu:notifications-updated"

        });

    }


    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initializeUnreadPolling,

            { once: true }

        );

    } else {

        initializeUnreadPolling();

    }

})();