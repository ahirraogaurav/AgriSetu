document.addEventListener("submit", async function (event) {

    const form = event.target;

    if (!form.matches(".community-like-form")) {

        return;

    }

    event.preventDefault();

    const button = form.querySelector(".community-like-btn");

    if (button.disabled) {

        return;

    }

    const icon = button.querySelector("i");

    const label = button.querySelector(".community-like-label");

    const count = button.querySelector(".community-like-count");

    const errorBox = form.parentElement.querySelector(
        ".community-like-error"
    );

    const formData = new FormData(form);

    formData.set("action", button.value);

    button.disabled = true;

    errorBox.hidden = true;

    try {

        const response = await fetch(form.getAttribute("action"), {

            method: "POST",

            body: formData,

            credentials: "same-origin",

            headers: {

                "X-Requested-With": "XMLHttpRequest",

                "Accept": "application/json"

            }

        });

        if (!response.ok || response.redirected) {

            throw new Error("Unable to update your reaction.");

        }

        const result = await response.json();

        if (!result.success) {

            throw new Error(
                result.message || "Unable to update your reaction."
            );

        }

        count.textContent = result.like_count;

        button.classList.toggle(

            "is-liked",

            result.liked

        );

        button.setAttribute(

            "aria-pressed",

            String(result.liked)

        );

        if (result.liked) {

            button.value = "unlike";

            label.textContent = "Liked";

            icon.classList.remove("bi-hand-thumbs-up");

            icon.classList.add("bi-hand-thumbs-up-fill");

        } else {

            button.value = "like";

            label.textContent = "Like";

            icon.classList.remove("bi-hand-thumbs-up-fill");

            icon.classList.add("bi-hand-thumbs-up");

        }

    } catch (error) {

        console.error(error);

        errorBox.textContent = "Unable to update like. Please try again.";

        errorBox.hidden = false;

    } finally {

        button.disabled = false;

    }

});