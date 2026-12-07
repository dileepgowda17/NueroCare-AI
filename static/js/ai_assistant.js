document.addEventListener("DOMContentLoaded", function () {

    const assistant =
        document.getElementById("neurocare-ai-assistant");

    if (!assistant) {
        return;
    }

    const toggleButton =
        document.getElementById("ai-assistant-toggle");

    const closeButton =
        document.getElementById("ai-assistant-close");

    const panel =
        document.getElementById("ai-assistant-panel");

    const form =
        document.getElementById("ai-assistant-form");

    const input =
        document.getElementById("ai-assistant-input");

    const messages =
        document.getElementById("ai-assistant-messages");

    const typing =
        document.getElementById("ai-assistant-typing");

    if (
        !toggleButton ||
        !closeButton ||
        !panel ||
        !form ||
        !input ||
        !messages
    ) {
        return;
    }


    /* =========================================================
       Speech State
       ========================================================= */

    let currentUtterance = null;
    let currentSpeakButton = null;


    /* =========================================================
       Open assistant
       ========================================================= */

    toggleButton.addEventListener("click", function () {

        panel.hidden = false;

        toggleButton.style.display = "none";

        input.focus();

        scrollToBottom();

    });


    /* =========================================================
       Close assistant
       ========================================================= */

    closeButton.addEventListener("click", function () {

        stopCurrentSpeech();

        panel.hidden = true;

        toggleButton.style.display = "flex";

    });


    /* =========================================================
       Quick question buttons
       ========================================================= */

    const quickQuestions =
        document.querySelectorAll(".ai-quick-question");

    quickQuestions.forEach(function (button) {

        button.addEventListener("click", function () {

            const question =
                button.dataset.question || "";

            if (!question || input.disabled) {
                return;
            }

            input.value = question;

            form.requestSubmit();

        });

    });


    /* =========================================================
       Enter = send
       Shift + Enter = new line
       ========================================================= */

    input.addEventListener("keydown", function (event) {

        if (
            event.key === "Enter" &&
            !event.shiftKey
        ) {

            event.preventDefault();

            form.requestSubmit();

        }

    });


    /* =========================================================
       Send message
       ========================================================= */

    form.addEventListener(
        "submit",
        async function (event) {

            event.preventDefault();

            const message =
                input.value.trim();

            if (!message) {
                return;
            }

            addUserMessage(message);

            input.value = "";

            input.style.height = "auto";

            setLoading(true);


            try {

                const csrfElement =
                    document.getElementById(
                        "ai-assistant-csrf"
                    );

                const response =
                    await fetch(
                        "/ai-assistant/chat",
                        {
                            method: "POST",

                            headers: {
                                "Content-Type":
                                    "application/json",

                                "X-CSRFToken":
                                    csrfElement
                                        ? csrfElement.value
                                        : ""
                            },

                            body: JSON.stringify({

                                message: message,

                                conversation:
                                    getConversation()

                            })

                        }
                    );


                const data =
                    await response.json();


                if (
                    !response.ok ||
                    !data.success
                ) {

                    throw new Error(
                        data.error ||
                        "The AI assistant could not respond."
                    );

                }


                addAssistantMessage(
                    data.reply
                );


            } catch (error) {

                console.error(
                    "NeuroCare AI Assistant:",
                    error
                );


                addAssistantMessage(
                    "Sorry, I couldn't process your request right now. Please try again."
                );


            } finally {

                setLoading(false);

            }

        }
    );


    /* =========================================================
       Add user message
       ========================================================= */

    function addUserMessage(message) {

        const wrapper =
            document.createElement("div");

        wrapper.className =
            "ai-message ai-message-user";


        wrapper.innerHTML = `

            <div class="ai-message-content">

                <div class="ai-message-bubble">

                    ${escapeHtml(message)}

                </div>

            </div>

        `;


        messages.appendChild(wrapper);

        scrollToBottom();

    }


    /* =========================================================
       Add assistant message
       ========================================================= */

    function addAssistantMessage(message) {

        const wrapper =
            document.createElement("div");

        wrapper.className =
            "ai-message ai-message-bot";


        const avatar =
            document.createElement("div");

        avatar.className =
            "ai-message-avatar";

        avatar.innerHTML =
            '<i class="fa-solid fa-robot"></i>';


        const content =
            document.createElement("div");

        content.className =
            "ai-message-content";


        const bubble =
            document.createElement("div");

        bubble.className =
            "ai-message-bubble";


        bubble.innerHTML =
            formatAssistantMessage(message);


        /* =====================================================
           Read Aloud button
           ===================================================== */

        const speakButton =
            document.createElement("button");

        speakButton.type =
            "button";

        speakButton.className =
            "ai-speak-button";

        speakButton.innerHTML =
            '<i class="fa-solid fa-volume-high"></i> Listen';

        speakButton.title =
            "Read this response aloud";


        speakButton.addEventListener(
            "click",
            function () {

                speakText(
                    message,
                    speakButton
                );

            }
        );


        content.appendChild(bubble);

        content.appendChild(speakButton);

        wrapper.appendChild(avatar);

        wrapper.appendChild(content);

        messages.appendChild(wrapper);

        scrollToBottom();

    }


    /* =========================================================
       Conversation context
       ========================================================= */

    function getConversation() {

        const conversation = [];

        const messageElements =
            messages.querySelectorAll(
                ".ai-message"
            );


        messageElements.forEach(
            function (element) {

                const bubble =
                    element.querySelector(
                        ".ai-message-bubble"
                    );


                if (!bubble) {
                    return;
                }


                const text =
                    bubble.innerText.trim();


                if (!text) {
                    return;
                }


                if (
                    element.classList.contains(
                        "ai-message-user"
                    )
                ) {

                    conversation.push({

                        role: "user",

                        content: text

                    });

                }


                if (
                    element.classList.contains(
                        "ai-message-bot"
                    )
                ) {

                    conversation.push({

                        role: "assistant",

                        content: text

                    });

                }

            }
        );


        return conversation.slice(-12);

    }


    /* =========================================================
       Loading state
       ========================================================= */

    function setLoading(isLoading) {

        if (typing) {

            typing.hidden =
                !isLoading;

        }

        input.disabled =
            isLoading;


        const sendButton =
            document.getElementById(
                "ai-assistant-send"
            );


        if (sendButton) {

            sendButton.disabled =
                isLoading;

        }


        if (isLoading) {

            scrollToBottom();

        }

    }


    /* =========================================================
       Scroll chat to bottom
       ========================================================= */

    function scrollToBottom() {

        messages.scrollTop =
            messages.scrollHeight;

    }


    /* =========================================================
       Basic HTML escaping
       ========================================================= */

    function escapeHtml(text) {

        const div =
            document.createElement("div");

        div.textContent =
            text;

        return div.innerHTML;

    }


    /* =========================================================
       Basic formatting for AI responses
       ========================================================= */

    function formatAssistantMessage(text) {

        return escapeHtml(text)
            .replace(/\n/g, "<br>");

    }


    /* =========================================================
       Clean AI response before speech
       ========================================================= */

    function cleanTextForSpeech(text) {

        let cleanText =
            String(text || "");


        /* Remove pictographic emoji characters */

        cleanText =
            cleanText.replace(
                /[\u{1F000}-\u{1FAFF}\u{1FC00}-\u{1FFFD}]/gu,
                ""
            );


        /* Remove common symbol/emoji ranges */

        cleanText =
            cleanText.replace(
                /[\u{2300}-\u{23FF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}]/gu,
                ""
            );


        /* Remove variation selectors,
           zero-width joiners and keycaps */

        cleanText =
            cleanText.replace(
                /[\uFE0E\uFE0F\u200D\u20E3]/g,
                ""
            );


        /* Remove Markdown headings */

        cleanText =
            cleanText.replace(
                /^\s*#{1,6}\s*/gm,
                ""
            );


        /* Remove bold / italic Markdown */

        cleanText =
            cleanText.replace(
                /(\*\*|__|\*|_)/g,
                ""
            );


        /* Remove Markdown code markers */

        cleanText =
            cleanText.replace(
                /[`~]/g,
                ""
            );


        /* Remove bullet characters */

        cleanText =
            cleanText.replace(
                /^[\s]*[-•●▪◦]\s*/gm,
                ""
            );


        /* Remove numbered-list formatting */

        cleanText =
            cleanText.replace(
                /^\s*\d+[.)]\s*/gm,
                ""
            );


        /* Remove decorative symbols */

        cleanText =
            cleanText.replace(
                /[|{}[\]<>]/g,
                " "
            );


        /* Remove repeated punctuation */

        cleanText =
            cleanText.replace(
                /[!?]{2,}/g,
                "."
            );


        /* Convert colons into natural pauses */

        cleanText =
            cleanText.replace(
                /:\s*/g,
                ". "
            );


        /* Remove excessive spaces */

        cleanText =
            cleanText.replace(
                /\s+/g,
                " "
            );


        /* Clean spaces before punctuation */

        cleanText =
            cleanText.replace(
                /\s+([,.!?])/g,
                "$1"
            );


        return cleanText.trim();

    }


    /* =========================================================
       Read assistant response aloud
       Uses browser/device DEFAULT voice
       ========================================================= */

    function speakText(text, button) {

        if (!("speechSynthesis" in window)) {

            alert(
                "Text-to-speech is not supported by this browser."
            );

            return;
        }


        /* Same button while speaking = STOP */

        if (
            currentSpeakButton === button &&
            window.speechSynthesis.speaking
        ) {

            stopCurrentSpeech();

            return;

        }


        /* Stop previous speech */

        stopCurrentSpeech();


        /* Clean response */

        const speechText =
            cleanTextForSpeech(text);


        if (!speechText) {

            return;

        }


        /*
         * No voice is forced.
         * No language is forced.
         *
         * Browser/device chooses its
         * default available voice.
         */

        const utterance =
            new SpeechSynthesisUtterance(
                speechText
            );


        utterance.rate =
            1.08;

        utterance.pitch =
            1.0;

        utterance.volume =
            1.0;


        currentUtterance =
            utterance;

        currentSpeakButton =
            button;


        setSpeakButtonToStop(
            button
        );


        utterance.onend =
            function () {

                resetSpeakButton(
                    button
                );

                currentUtterance =
                    null;

                currentSpeakButton =
                    null;

            };


        utterance.onerror =
            function (event) {

                console.log(
                    "Speech synthesis:",
                    event.error
                );


                resetSpeakButton(
                    button
                );

                currentUtterance =
                    null;

                currentSpeakButton =
                    null;

            };


        window.speechSynthesis.speak(
            utterance
        );

    }


    /* =========================================================
       Stop current speech
       ========================================================= */

    function stopCurrentSpeech() {

        if (
            "speechSynthesis" in window
        ) {

            window.speechSynthesis.cancel();

        }


        if (currentSpeakButton) {

            resetSpeakButton(
                currentSpeakButton
            );

        }


        currentUtterance =
            null;

        currentSpeakButton =
            null;

    }


    /* =========================================================
       Change button to STOP
       ========================================================= */

    function setSpeakButtonToStop(
        button
    ) {

        button.innerHTML =
            '<i class="fa-solid fa-stop"></i> Stop';

        button.classList.add(
            "speaking"
        );

    }


    /* =========================================================
       Reset button to LISTEN
       ========================================================= */

    function resetSpeakButton(
        button
    ) {

        if (!button) {

            return;

        }


        button.innerHTML =
            '<i class="fa-solid fa-volume-high"></i> Listen';

        button.classList.remove(
            "speaking"
        );

    }

});