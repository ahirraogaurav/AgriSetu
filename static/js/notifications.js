document.addEventListener("DOMContentLoaded", function () {

    const badge = document.getElementById(
        "platformNotificationBadge"
    );

    if (!badge) {
        return;
    }

    let updating = false;

    async function updateNotifications() {

        if (
            updating
            || document.visibilityState !== "visible"
        ) {
            return;
        }

        updating = true;

        try {

            const response = await fetch(

                badge.dataset.countUrl,

                {

                    credentials: "same-origin",

                    cache: "no-store"

                }

            );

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

            badge.textContent = count > 99
                ? "99+"
                : String(count);

            badge.hidden = count === 0;

        } catch (error) {

            // Keep the previous notification count.

        } finally {

            updating = false;

        }

    }

    updateNotifications();

    setInterval(updateNotifications, 15000);

    document.addEventListener(

        "visibilitychange",

        function () {

            if (document.visibilityState === "visible") {

                updateNotifications();

            }

        }

    );

});