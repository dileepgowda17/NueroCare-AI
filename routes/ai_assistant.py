"""NeuroCare AI Assistant routes."""

from flask import Blueprint, jsonify, request

from services.ai_assistant_service import ask_assistant
from utils.decorators import role_required


ai_assistant_bp = Blueprint(
    "ai_assistant",
    __name__,
    url_prefix="/ai-assistant",
)


@ai_assistant_bp.route("/chat", methods=["POST"])
@role_required("doctor", "patient")
def chat():
    """Handle AI assistant chat requests."""

    data = request.get_json(silent=True) or {}

    message = (data.get("message") or "").strip()
    conversation = data.get("conversation") or []

    if not message:
        return jsonify({
            "success": False,
            "error": "Please enter a message."
        }), 400

    if len(message) > 4000:
        return jsonify({
            "success": False,
            "error": "Message is too long."
        }), 400

    try:
        reply = ask_assistant(
            user_message=message,
            conversation=conversation,
        )

        return jsonify({
            "success": True,
            "reply": reply,
        })

    except Exception as exc:
        print(f"AI Assistant error: {exc}")

        return jsonify({
            "success": False,
            "error": "The AI assistant is temporarily unavailable."
        }), 500