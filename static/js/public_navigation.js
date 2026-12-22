document.addEventListener("DOMContentLoaded", function () {

    const navbar = document.getElementById("mainNavbar");

    if (!navbar || !window.bootstrap) {
        return;
    }

    navbar.querySelectorAll("a.nav-link").forEach(function (link) {

        link.addEventListener("click", function (event) {

            if (
                event.ctrlKey ||
                event.metaKey ||
                event.shiftKey ||
                event.altKey
            ) {
                return;
            }

            if (!navbar.classList.contains("show")) {
                return;
            }

            const collapse =
                bootstrap.Collapse.getOrCreateInstance(
                    navbar,
                    { toggle: false }
                );

            if (
                link.origin === window.location.origin &&
                link.pathname === window.location.pathname &&
                link.hash
            ) {

                const target = document.getElementById(
                    link.hash.substring(1)
                );

                if (target) {

                    navbar.addEventListener(
                        "hidden.bs.collapse",
                        function () {
                            target.scrollIntoView({
                                block: "start"
                            });
                        },
                        { once: true }
                    );

                }

            }

            collapse.hide();

        });

    });

});