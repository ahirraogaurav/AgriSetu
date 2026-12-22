(function () {

    let activePage = null;

    let cleanupAssistant = null;


    function stopAssistant() {

        if (cleanupAssistant) {

            cleanupAssistant();

            cleanupAssistant = null;

        }

        activePage = null;

    }


    function initAssistant() {

        const root = document.querySelector(".assistant-page");

        if (root && root === activePage) return;

        stopAssistant();

        if (!root) return;

        const chatMessages = root.querySelector("[data-latest-page]");

        if (!chatMessages) return;

        const messageForm = root.querySelector("#assistantMessageForm");

        const sendButton = root.querySelector("#assistantSendButton");

        const statusBox = root.querySelector("#assistantStatus");

        const conversationTitle = root.querySelector(
            "#assistantConversationTitle"
        );

        const messageInput = messageForm?.querySelector(
            '[name="content"]'
        );

        const controller = new AbortController();

        const signal = controller.signal;

        const timers = new Set();

        activePage = root;

        let isSending = false;


        // Cleanup

        cleanupAssistant = function () {

            controller.abort();

            timers.forEach(timer => clearTimeout(timer));

            timers.clear();

        };


        // Create HTML elements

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


        // Scroll to latest message

        function scrollToBottom() {

            if (!signal.aborted) {

                chatMessages.scrollTop = chatMessages.scrollHeight;

            }

        }


        // Status messages

        function showStatus(message, type = "info") {

            if (!statusBox || signal.aborted) return;

            statusBox.textContent = message;

            statusBox.classList.remove(

                "status-error",

                "status-info"

            );

            if (message) {

                statusBox.classList.add(

                    type === "error"

                        ? "status-error"

                        : "status-info"

                );

            }

        }


        // Create chat message

        function createMessage(role, content, formattedContent = null) {

            const isUser = role === "user";

            const article = createElement(

                "article",

                "assistant-message " +

                (isUser ? "user-message" : "ai-message")

            );

            const avatar = createElement(

                "div",

                "assistant-message-avatar"

            );

            avatar.appendChild(

                createElement(

                    "i",

                    isUser ? "bi bi-person" : "bi bi-robot"

                )

            );

            const body = createElement(

                "div",

                "assistant-message-body"

            );

            const name = createElement(

                "strong",

                "",

                isUser ? "You" : "AgriSetu Assistant"

            );

            const text = createElement(

                "div",

                "assistant-message-text"

            );

            if (

                role === "assistant"

                && typeof formattedContent === "string"

            ) {

                text.classList.add("assistant-rich-text");

                // Only accept HTML sanitized by the Django backend.

                text.innerHTML = formattedContent;

            } else {

                text.textContent = content;

            }

            body.append(name, text);


            // Copy response button

            if (!isUser) {

                const actions = createElement(

                    "div",

                    "assistant-response-actions"

                );

                const copyButton = createElement(

                    "button",

                    "assistant-copy-btn"

                );

                copyButton.type = "button";

                copyButton.dataset.copyResponse = "";

                copyButton.dataset.copyText = content;

                copyButton.append(

                    createElement("i", "bi bi-copy"),

                    createElement(

                        "span",

                        "assistant-copy-label",

                        "Copy"

                    )

                );

                actions.appendChild(copyButton);

                body.appendChild(actions);

            }

            article.append(avatar, body);

            return article;

        }


        // AI typing indicator

        function createTypingIndicator() {

            const article = createElement(

                "article",

                "assistant-message ai-message assistant-typing"

            );

            article.setAttribute("role", "status");

            const avatar = createElement(

                "div",

                "assistant-message-avatar"

            );

            avatar.appendChild(

                createElement("i", "bi bi-robot")

            );

            const body = createElement(

                "div",

                "assistant-message-body"

            );

            const indicator = createElement(

                "div",

                "assistant-typing-indicator"

            );

            for (let i = 0; i < 3; i++) {

                indicator.appendChild(

                    document.createElement("span")

                );

            }

            body.append(

                createElement(

                    "strong",

                    "",

                    "AgriSetu Assistant"

                ),

                indicator,

                createElement(

                    "div",

                    "assistant-typing-label",

                    "Generating response..."

                )

            );

            article.append(avatar, body);

            return article;

        }


        // Enable and disable sending controls

        function setSendingState(sending) {

            if (signal.aborted) return;

            isSending = sending;

            if (messageInput) {

                messageInput.disabled = sending;

            }

            if (sendButton) {

                sendButton.disabled = sending;

            }

            root.querySelectorAll(

                'button[form="assistantSuggestionOne"], ' +

                'button[form="assistantSuggestionTwo"]'

            ).forEach(function (button) {

                button.disabled = sending;

            });

        }


        // Update conversation title

        function updateTitle(title) {

            if (!title || signal.aborted) return;

            if (conversationTitle) {

                conversationTitle.textContent = title;

            }

            const historyTitle = root.querySelector(

                ".assistant-history-link.active strong"

            );

            if (historyTitle) {

                historyTitle.textContent = title;

            }

            const renameInput = root.querySelector(

                '.assistant-settings input[name="title"]'

            );

            if (renameInput) {

                renameInput.value = title;

            }

        }


        // Send AI message

        async function handleMessageSubmit(event) {

            if (chatMessages.dataset.latestPage !== "true") {

                // Preserve normal submission on older history pages.

                return;

            }

            event.preventDefault();

            if (isSending || signal.aborted) return;

            const form = event.currentTarget;

            const formData = new FormData(form);

            const content = String(

                formData.get("content") || ""

            ).trim();

            if (!content) {

                showStatus("Please enter a message.", "error");

                return;

            }

            formData.set("content", content);

            showStatus("");

            setSendingState(true);

            const welcome = root.querySelector("#assistantWelcome");

            if (welcome) {

                welcome.hidden = true;

            }

            const pendingMessage = createMessage(

                "user",

                content

            );

            const typingIndicator = createTypingIndicator();

            chatMessages.append(

                pendingMessage,

                typingIndicator

            );

            scrollToBottom();

            try {

                const response = await fetch(form.action, {

                    method: "POST",

                    body: formData,

                    credentials: "same-origin",

                    signal,

                    headers: {

                        "X-Requested-With": "XMLHttpRequest",

                        "Accept": "application/json"

                    }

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

                        "Unable to confirm the response. Refresh the conversation."

                    );

                }

                const data = await response.json();

                if (signal.aborted) return;

                if (

                    !response.ok

                    || !data.success

                    || !data.assistant_message

                ) {

                    throw new Error(

                        data.error || "Unable to generate a response."

                    );

                }


                // Keep submitted user message visible.

                typingIndicator.remove();

                chatMessages.appendChild(

                    createMessage(

                        "assistant",

                        data.assistant_message.content,

                        data.assistant_message.formatted_content

                    )

                );

                messageInput.value = "";

                if (welcome) {

                    welcome.remove();

                }

                updateTitle(data.conversation_title);

                showStatus("");

                scrollToBottom();

            } catch (error) {

                if (signal.aborted) return;

                pendingMessage.remove();

                typingIndicator.remove();

                if (welcome) {

                    welcome.hidden = false;

                }

                messageInput.value = content;

                showStatus(

                    error.message ||

                    "Unable to confirm the response. Refresh the conversation before retrying.",

                    "error"

                );

            } finally {

                if (!signal.aborted) {

                    setSendingState(false);

                    if (document.visibilityState === "visible") {

                        messageInput.focus();

                    }

                }

            }

        }


        // Initialize message forms

        if (messageForm && messageInput) {

            messageForm.addEventListener(

                "submit",

                handleMessageSubmit,

                { signal }

            );

            [

                "assistantSuggestionOne",

                "assistantSuggestionTwo"

            ].forEach(function (formId) {

                const form = root.querySelector("#" + formId);

                if (form) {

                    form.addEventListener(

                        "submit",

                        handleMessageSubmit,

                        { signal }

                    );

                }

            });


            // Enter to send

            messageInput.addEventListener(

                "keydown",

                function (event) {

                    if (

                        event.key === "Enter"

                        && !event.shiftKey

                        && !event.isComposing

                        && event.keyCode !== 229

                    ) {

                        event.preventDefault();

                        if (!isSending && messageInput.value.trim()) {

                            messageForm.requestSubmit();

                        }

                    }

                },

                { signal }

            );

        }


        // Copy assistant response

        chatMessages.addEventListener(

            "click",

            async function (event) {

                const copyButton = event.target.closest(

                    "[data-copy-response]"

                );

                if (!copyButton || copyButton.disabled) return;

                const content = copyButton.dataset.copyText || "";

                const label = copyButton.querySelector(

                    ".assistant-copy-label"

                );

                const icon = copyButton.querySelector("i");

                copyButton.disabled = true;

                try {

                    await navigator.clipboard.writeText(content);

                    if (signal.aborted) return;

                    if (label) label.textContent = "Copied!";

                    if (icon) icon.className = "bi bi-check-lg";

                } catch (error) {

                    if (signal.aborted) return;

                    if (label) label.textContent = "Copy failed";

                }

                const timer = setTimeout(function () {

                    timers.delete(timer);

                    if (signal.aborted) return;

                    if (label) label.textContent = "Copy";

                    if (icon) icon.className = "bi bi-copy";

                    copyButton.disabled = false;

                }, 2000);

                timers.add(timer);

            },

            { signal }

        );


        // Initial scroll

        if (chatMessages.dataset.latestPage === "true") {

            scrollToBottom();

        }

    }


    // Initial page load

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initAssistant,

            { once: true }

        );

    } else {

        initAssistant();

    }


    // Partial navigation

    document.addEventListener(

        "agrisetu:page-load",

        initAssistant

    );

    document.addEventListener(

        "agrisetu:page-unload",

        stopAssistant

    );


    window.addEventListener("pagehide", function (event) {

        if (!event.persisted) {

            stopAssistant();

        }

    });

})();