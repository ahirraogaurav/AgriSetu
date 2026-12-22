document.addEventListener("DOMContentLoaded", function () {

    const sidebar = document.getElementById("farmerSidebar");

    const toggle = document.getElementById("sidebarToggle");

    const overlay = document.getElementById("sidebarOverlay");

    const body = document.body;

    const desktop = window.matchMedia("(min-width: 992px)");

    if (!sidebar || !toggle || !overlay) {

        return;

    }

    function updateToggle() {

        const expanded = desktop.matches

            ? !body.classList.contains("sidebar-collapsed")

            : sidebar.classList.contains("open");

        toggle.setAttribute("aria-expanded", String(expanded));

        toggle.setAttribute(
            "aria-label",
            expanded ? "Close navigation" : "Open navigation"
        );

    }

    function openMobileSidebar() {

        sidebar.classList.add("open");

        overlay.classList.add("show");

        body.style.overflow = "hidden";

        updateToggle();

    }

    function closeMobileSidebar() {

        sidebar.classList.remove("open");

        overlay.classList.remove("show");

        body.style.overflow = "";

        updateToggle();

    }

    toggle.addEventListener("click", function () {

        if (desktop.matches) {

            body.classList.toggle("sidebar-collapsed");

            updateToggle();

        } else {

            if (sidebar.classList.contains("open")) {

                closeMobileSidebar();

            } else {

                openMobileSidebar();

            }

        }

    });

    overlay.addEventListener("click", closeMobileSidebar);

    document.addEventListener("keydown", function (event) {

        if (event.key === "Escape" && !desktop.matches) {

            closeMobileSidebar();

        }

    });

    desktop.addEventListener("change", function () {

        closeMobileSidebar();

        updateToggle();

    });

    updateToggle();

});