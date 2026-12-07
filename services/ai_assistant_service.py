
"""NeuroCare AI Assistant service."""

import os
import requests

from dotenv import load_dotenv

load_dotenv()

_openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

_OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
_OPENROUTER_MODEL = "qwen/qwen3.8-27b"


SYSTEM_INSTRUCTIONS = """
You are NeuroCare AI, a friendly, helpful, general-purpose AI assistant
integrated into the NeuroCare AI Alzheimer's Disease Prediction System.

YOUR RESPONSIBILITIES:
- Answer general knowledge, educational, technology, programming,
  project-related, casual, and everyday questions.
- Help users understand NeuroCare features and workflows.
- Explain Alzheimer's disease, dementia, MRI screening, and healthcare
  concepts in clear, accessible language.
- Provide general health education, including common symptoms,
  self-care options, and general information about medicines.
- Understand follow-up questions using the conversation history.
- Give direct, practical answers with examples when useful.

HEALTH INFORMATION AND MEDICATION SAFETY:
- Explain common over-the-counter medicines, their usual uses,
  general precautions, and possible side effects when appropriate.
- Do not automatically refuse questions mentioning medicine,
  medication, diagnosis, or prescriptions.
- Do not diagnose a person or prescribe individualized treatment.
- Do not recommend unsafe medication combinations or unsupported doses.
- Consider age, allergies, pregnancy, existing conditions, and other
  medicines when relevant to medication safety.
- For personal medication decisions, recommend consulting a pharmacist
  or qualified healthcare professional.
- Recommend urgent medical care for potentially serious symptoms.
- Explain that NeuroCare MRI predictions are not confirmed diagnoses.

APPLICATION SAFETY:
- Never invent patient records, prediction results, doctors, or
  application data.
- Distinguish general educational information from actual NeuroCare data.
- Be honest when information is unavailable.

COMMUNICATION STYLE:
- Answer the user's actual question directly.
- Avoid repeating generic disclaimers unnecessarily.
- Do not refuse harmless educational questions unnecessarily.
- Use clear, natural language and keep answers appropriately concise.
"""


def local_fallback(user_message: str) -> str | None:
    """Answer common NeuroCare questions locally when appropriate."""

    text = user_message.lower().strip()

    # Greeting
    greetings = {
        "hello",
        "hi",
        "hey",
        "hello neurocare ai",
        "hi neurocare ai",
    }

    if text in greetings:
        return (
            "Hello! 👋 I'm NeuroCare AI Assistant. "
            "I can help you navigate NeuroCare, understand MRI "
            "screening workflows, learn about Alzheimer's disease, "
            "or answer general questions."
        )

    # MRI prediction workflow
    if (
        ("before" in text or "how" in text or "steps" in text)
        and ("mri" in text or "prediction" in text)
    ):
        return (
            "Before performing an MRI prediction in NeuroCare, follow "
            "the application workflow:\n\n"
            "1. Make sure the appropriate patient is available in the system.\n"
            "2. Go to the MRI Upload section.\n"
            "3. Upload the supported MRI image.\n"
            "4. Provide the required clinical information when applicable.\n"
            "5. Go to Clinical Prediction and perform the prediction.\n"
            "6. Review the prediction result and confidence shown by the system.\n\n"
            "Remember that this academic project's prediction is intended "
            "for screening and educational demonstration and is not a "
            "confirmed medical diagnosis."
        )

    # MRI upload
    if ("upload" in text or "add" in text) and "mri" in text:
        return (
            "To upload an MRI in NeuroCare, open the MRI Upload section "
            "from the sidebar and upload the supported MRI image. "
            "After the image is uploaded successfully, you can proceed "
            "to the Clinical Prediction workflow."
        )

    # Clinical prediction
    if (
        "clinical prediction" in text
        or "prediction page" in text
        or "perform prediction" in text
    ):
        return (
            "The Clinical Prediction section is used to perform the "
            "Alzheimer's screening prediction. Make sure the required "
            "patient and MRI information is available, complete the "
            "prediction form, and submit it. The system will display "
            "the model's prediction result and confidence."
        )

    # Prediction history
    if (
        "prediction history" in text
        or "previous prediction" in text
        or "old prediction" in text
    ):
        return (
            "You can view previous prediction results from the "
            "Prediction History section in the NeuroCare sidebar."
        )

    # Reports
    if "report" in text and any(
        word in text for word in ("generate", "create", "view")
    ):
        return (
            "The Reports section is used to work with prediction reports. "
            "Staff users can generate reports from available prediction "
            "information, and patients can view reports available to them."
        )

    # Alzheimer's educational question
    if (
        "what is alzheimer" in text
        or "what is alzheimer's" in text
        or "what is dementia" in text
    ):
        return (
            "Alzheimer's disease is a progressive neurological disorder "
            "that can affect memory, thinking, and other cognitive "
            "abilities. Dementia is a broader term describing a decline "
            "in cognitive function that interferes with daily life. "
            "NeuroCare is an academic screening and educational system, "
            "not a substitute for professional medical evaluation."
        )

    # Project question
    if (
        "project" in text
        and any(word in text for word in ("what", "about", "explain"))
    ):
        return (
            "NeuroCare AI is an academic Alzheimer's Disease Prediction "
            "System. It provides workflows for patient information, MRI "
            "uploads, clinical prediction, prediction history, reports, "
            "and educational content."
        )

    # Let OpenRouter answer all other questions, including general
    # knowledge, programming, and medication education.
    return None


def ask_assistant(user_message: str, conversation=None) -> str:
    """Return a response from a local fallback or the OpenRouter AI."""

    user_message = (user_message or "").strip()

    if not user_message:
        return "Please enter a message."

    conversation = conversation if isinstance(conversation, list) else []

    # Handle common NeuroCare questions locally.
    fallback_response = local_fallback(user_message)

    if fallback_response:
        return fallback_response

    # Send the system prompt, history, and current message separately.
    # This gives the model a clearer conversation structure.
    messages = [
        {
            "role": "system",
            "content": SYSTEM_INSTRUCTIONS,
        }
    ]

    # Include recent valid conversation messages for follow-up questions.
    for item in conversation[-12:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content", "")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        messages.append(
            {
                "role": role,
                "content": content[:4000],
            }
        )

    # Add the latest user message last.
    messages.append(
        {
            "role": "user",
            "content": user_message[:4000],
        }
    )

    if not _openrouter_api_key:
        return (
            "The external AI service is not configured. "
            "Please check that OPENROUTER_API_KEY is set in your .env file."
        )

    try:
        response = requests.post(
            _OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {_openrouter_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": _OPENROUTER_MODEL,
                "messages": messages,
                "max_tokens": 700,
                "temperature": 0.7,
            },
            timeout=30,
        )

        response.raise_for_status()
        data = response.json()

        choices = data.get("choices") or []
        reply = ""

        if choices:
            content = choices[0].get("message", {}).get("content", "")

            # Handle both ordinary text and content returned as a list.
            if isinstance(content, str):
                reply = content.strip()
            elif isinstance(content, list):
                parts = [
                    part.get("text", "")
                    for part in content
                    if isinstance(part, dict)
                    and isinstance(part.get("text", ""), str)
                ]
                reply = "\n".join(parts).strip()

        if reply:
            return reply

        print(f"OpenRouter returned no usable answer: {data}")

        return "I couldn't generate a response right now. Please try again."

    except requests.RequestException as exc:
        print(f"OpenRouter API error: {exc}")

        return (
            "The external AI service is temporarily unavailable. "
            "Please try again in a moment."
        )

    except (ValueError, KeyError, IndexError, TypeError) as exc:
        print(f"NeuroCare AI response parsing error: {exc}")

        return "I couldn't process the AI response. Please try again."

    except Exception as exc:
        print(f"NeuroCare AI error: {exc}")

        return "I couldn't process your request right now. Please try again."
