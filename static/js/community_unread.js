document.addEventListener("DOMContentLoaded", function () {

    const badge = document.getElementById(
        "sidebarUnreadCount"
    );

    if (!badge) {
        return;
    }

    const unreadUrl = badge.dataset.unreadUrl;

    let updating = false;

    let timer = null;


    async function updateUnreadCount() {

        if (
            updating
            || document.visibilityState !== "visible"
        ) {
            return;
        }

        updating = true;

        try {

            const response = await fetch(unreadUrl, {

                credentials: "same-origin",

                cache: "no-store"

            });

            if (!response.ok || response.redirected) {

                return;

            }

            const contentType = response.headers.get(
                "content-type"
            ) || "";

            if (!contentType.includes("application/json")) {

                return;

            }

            const data = await response.json();

            const count = Number(data.unread_count);

            if (

                data.status !== "success"

                || !Number.isSafeInteger(count)

                || count < 0

            ) {

                return;

            }

            const label = count > 99
                ? "99+"
                : String(count);

            if (badge.textContent.trim() !== label) {

                badge.textContent = label;

            }

            badge.hidden = count === 0;

            const total = document.getElementById(
                "inboxUnreadTotal"
            );

            if (total) {

                total.textContent = count;

            }

        } catch (error) {

            // Keep the last known count if a request fails.

        } finally {

            updating = false;

        }

    }


    function startPolling() {

        if (timer !== null) {

            clearInterval(timer);

        }

        updateUnreadCount();

        timer = setInterval(
            updateUnreadCount,
            15000
        );

    }


    document.addEventListener(

        "visibilitychange",

        function () {

            if (document.visibilityState === "visible") {

                updateUnreadCount();

            }

        }

    );


    document.addEventListener(

        "community:messages-updated",

        updateUnreadCount

    );


    window.addEventListener("pagehide", function () {

        clearInterval(timer);
        timer = null;

    });


    window.addEventListener("pageshow", function (event) {

        if (event.persisted) {

            startPolling();

        }

    });

    startPolling();

});