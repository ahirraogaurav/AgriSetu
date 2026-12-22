(function () {

    let activeChat = null;

    let cleanupChat = null;

    function stopMessaging() {

        if (cleanupChat) {
            cleanupChat();
        }

        activeChat = null;
        cleanupChat = null;

    }


    function initCommunityMessaging() {

        const chatWindow = document.getElementById("chatWindow");

        if (activeChat && activeChat === chatWindow) return;

        stopMessaging();

        const history = document.getElementById("chatHistory");
        const form = document.getElementById("chatCompose");
        const sendButton = document.getElementById("chatSendButton");

        const disabledNotice = document.getElementById("chatDisabledNotice");
        const errorBox = document.getElementById("chatLiveError");
        const olderLink = document.getElementById("chatOlderLink");

        if (!chatWindow || !history || !form || !sendButton) {
            return;
        }

        const liveUrl = chatWindow.dataset.liveUrl;
        const liveEnabled = chatWindow.dataset.liveEnabled === "true";

        const input = form.querySelector("[name='content']");
        const csrfInput = form.querySelector("[name='csrfmiddlewaretoken']");

        if (!liveEnabled || !liveUrl || !input || !csrfInput) {
            return;
        }

        const token = csrfInput.value;

        const controller = new AbortController();
        const signal = controller.signal;

        activeChat = chatWindow;

        let sending = false;
        let pollPromise = null;
        let canSend = !form.hidden;
        let lastSignature = null;
        let pollTimer = null;


        // Error handling

        function showError(message) {

            if (signal.aborted || !errorBox) return;

            errorBox.textContent = message;
            errorBox.hidden = false;

        }

        function clearError() {

            if (!errorBox) return;

            errorBox.textContent = "";
            errorBox.hidden = true;

        }


        // Request handler

        async function requestData(options = {}) {

            signal.throwIfAborted();

            const response = await fetch(liveUrl, {

                credentials: "same-origin",

                cache: "no-store",

                ...options,

                signal

            });

            if (response.redirected) {

                throw new Error(
                    "Your session may have expired. Refresh the page."
                );

            }

            const contentType =
                response.headers.get("content-type") || "";

            if (!contentType.includes("application/json")) {

                throw new Error(
                    "Unable to access the conversation."
                );

            }

            const data = await response.json();

            signal.throwIfAborted();

            if (!response.ok || data.status !== "success") {

                throw new Error(
                    data.message || "Messaging request failed."
                );

            }

            return data;

        }


        // Create HTML elements safely

        function createElement(tag, className, content) {

            const element = document.createElement(tag);

            if (className) {
                element.className = className;
            }

            if (content !== undefined) {
                element.textContent = content;
            }

            return element;

        }


        // Message bubble

        function createMessage(message) {

            const row = createElement(

                "div",

                "chat-message-row " +

                (message.is_mine
                    ? "chat-message-mine"
                    : "chat-message-other")

            );

            const bubble = createElement(
                "div",
                "chat-message-bubble"
            );

            const content = createElement(
                "div",
                "chat-message-content",
                message.content
            );

            const meta = createElement(
                "div",
                "chat-message-meta"
            );

            meta.appendChild(

                createElement(
                    "span",
                    "",
                    message.created_at
                )

            );

            if (message.is_mine) {

                meta.appendChild(

                    createElement(

                        "span",

                        message.is_read
                            ? "chat-read-status"
                            : "",

                        message.is_read ? "Read" : "Sent"

                    )

                );

                if (message.delete_url) {

                    const deleteForm = document.createElement("form");

                    deleteForm.method = "POST";
                    deleteForm.action = message.delete_url;

                    const csrf = document.createElement("input");

                    csrf.type = "hidden";
                    csrf.name = "csrfmiddlewaretoken";
                    csrf.value = token;

                    deleteForm.appendChild(csrf);

                    const button = createElement(
                        "button",
                        "chat-delete-btn"
                    );

                    button.type = "submit";
                    button.title = "Delete message";

                    button.setAttribute(
                        "aria-label",
                        "Delete message"
                    );

                    button.appendChild(
                        createElement("i", "bi bi-trash")
                    );

                    deleteForm.appendChild(button);

                    deleteForm.addEventListener(
                        "submit",
                        function (event) {

                            if (!confirm(
                                "Delete this message for both participants?"
                            )) {

                                event.preventDefault();

                            }

                        }
                    );

                    meta.appendChild(deleteForm);

                }

            }

            bubble.appendChild(content);
            bubble.appendChild(meta);

            row.appendChild(bubble);

            return row;

        }


        // Scroll position

        function isNearBottom() {

            return history.scrollHeight
                - history.scrollTop
                - history.clientHeight < 80;

        }


        // Update conversation

        function updateChat(data, forceBottom = false) {

            if (signal.aborted) return;

            const followBottom =
                forceBottom || isNearBottom();

            const previousScroll = history.scrollTop;

            const signature = JSON.stringify(data.messages);

            if (signature !== lastSignature) {

                const fragment = document.createDocumentFragment();

                if (data.messages.length === 0) {

                    const empty = createElement(
                        "div",
                        "chat-empty"
                    );

                    empty.appendChild(
                        createElement("i", "bi bi-chat-text")
                    );

                    empty.appendChild(
                        createElement("h4", "", "No Messages Yet")
                    );

                    fragment.appendChild(empty);

                } else {

                    data.messages.forEach(function (message) {

                        fragment.appendChild(
                            createMessage(message)
                        );

                    });

                }

                history.replaceChildren(fragment);

                lastSignature = signature;

                history.scrollTop = followBottom

                    ? history.scrollHeight

                    : previousScroll;

            }

            canSend = data.can_send;

            form.hidden = !canSend;

            if (disabledNotice) {
                disabledNotice.hidden = canSend;
            }

            sendButton.disabled = sending || !canSend;

            input.disabled = !canSend;

            if (olderLink) {

                olderLink.hidden = !data.has_older;

            }

            const manualReadForm =
                document.querySelector(".chat-read-form");

            if (manualReadForm) {

                manualReadForm.hidden = true;

            }

        }


        // Automatic read receipts

        async function markRead(data) {

            if (

                signal.aborted

                || !data.has_unread

                || !data.latest_id

                || document.visibilityState !== "visible"

                || !isNearBottom()

            ) {

                return;

            }

            const formData = new FormData();

            formData.append("csrfmiddlewaretoken", token);

            formData.append("action", "read");

            formData.append(
                "through_message_id",
                String(data.latest_id)
            );

            try {

                await requestData({

                    method: "POST",

                    body: formData

                });

                document.dispatchEvent(

                    new Event("community:messages-updated")

                );

            } catch (error) {

                // Retry during the next automatic update.

            }

        }


        // Receive new messages

        function refreshMessages() {

            if (

                signal.aborted

                || pollPromise

                || sending

                || document.visibilityState !== "visible"

            ) {

                return;

            }

            pollPromise = (async function () {

                try {

                    const data = await requestData();

                    updateChat(data);

                    await markRead(data);

                } catch (error) {

                    showError(error.message);

                }

            })().finally(function () {

                pollPromise = null;

            });

        }


        // Send message without refreshing

        form.addEventListener("submit", async function (event) {

            event.preventDefault();

            if (signal.aborted || sending || !canSend) {
                return;
            }

            if (!input.value.trim()) {

                input.focus();

                return;

            }

            sending = true;

            sendButton.disabled = true;

            input.readOnly = true;

            clearError();

            try {

                if (pollPromise) {

                    await pollPromise;

                }

                if (signal.aborted || !canSend) return;

                const formData = new FormData(form);

                formData.set("action", "send");

                const data = await requestData({

                    method: "POST",

                    body: formData

                });

                input.value = "";

                updateChat(data, true);

                await markRead(data);

            } catch (error) {

                showError(error.message);

            } finally {

                sending = false;

                if (!signal.aborted) {

                    input.readOnly = false;

                    sendButton.disabled = !canSend;

                    if (canSend) {
                        input.focus();
                    }

                }

            }

        }, { signal });


        // Stop background polling

        function stopPolling() {

            if (pollTimer !== null) {

                clearInterval(pollTimer);

                pollTimer = null;

            }

        }


        // Start background polling

        function startPolling() {

            if (

                signal.aborted

                || pollTimer !== null

                || document.visibilityState !== "visible"

            ) {

                return;

            }

            refreshMessages();

            pollTimer = setInterval(

                refreshMessages,

                5000

            );

        }


        // Pause when browser tab is hidden

        document.addEventListener(

            "visibilitychange",

            function () {

                if (document.visibilityState === "visible") {

                    startPolling();

                } else {

                    stopPolling();

                }

            },

            { signal }

        );


        // Cleanup when leaving conversation

        cleanupChat = function () {

            stopPolling();

            controller.abort();

        };


        // Initial load

        history.scrollTop = history.scrollHeight;

        startPolling();

    }


    // Initial page load

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initCommunityMessaging,

            { once: true }

        );

    } else {

        initCommunityMessaging();

    }


    // Partial navigation events

    document.addEventListener(

        "agrisetu:page-load",

        initCommunityMessaging

    );

    document.addEventListener(

        "agrisetu:page-unload",

        stopMessaging

    );


    window.addEventListener("pagehide", function (event) {

        if (!event.persisted) {

            stopMessaging();

        }

    });

})();