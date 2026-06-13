import os
from typing import Any, Dict

import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"


def build_context(thread_history: str, memory_text: str, cross_thread_text: str) -> str:
    prompt = [
        "You are an AI assistant for a multi-threaded chat application.",
        "Use the user message and the shared knowledge from universal memory.",
        "Provide a helpful response and keep the tone concise and friendly.",
        "\n---\n",
        "Universal memory:\n",
        memory_text,
        "\n---\n",
        "Related content from other threads:\n",
        cross_thread_text,
        "\n---\n",
        "Current thread history:\n",
        thread_history,
        "\n---\n",
    ]
    return "\n".join(prompt)


def extract_response(data: Dict[str, Any]) -> str:
    if not isinstance(data, dict):
        return "Unable to parse Gemini response."

    candidates = data.get("candidates")
    if isinstance(candidates, list) and candidates:
        first_candidate = candidates[0]
        if isinstance(first_candidate, dict):
            output = first_candidate.get("output")
            if isinstance(output, str) and output.strip():
                return output.strip()
            if isinstance(output, dict):
                text = output.get("text")
                if isinstance(text, str) and text.strip():
                    return text.strip()

    error = data.get("error")
    if isinstance(error, dict):
        return error.get("message", "Gemini API returned an error.")

    return data.get("output", "Gemini did not return a response.")


def call_gemini(user_message: str, thread_context: str, memory_text: str, cross_thread_text: str) -> str:
    api_key = GEMINI_API_KEY
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in the environment.")

    prompt_text = build_context(thread_context, memory_text, cross_thread_text)
    prompt_text += "\nUser: " + user_message + "\nAssistant:"

    payload = {
        "prompt": {
            "text": prompt_text,
        },
        "temperature": 0.2,
        "maxOutputTokens": 512,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    response = requests.post(GEMINI_URL, headers=headers, json=payload, timeout=30)
    try:
        response_data = response.json()
    except ValueError:
        raise ValueError("Gemini API returned a malformed response.")

    if response.status_code not in (200, 201):
        error_message = None
        if isinstance(response_data, dict):
            error_message = response_data.get("error", {}).get("message")
        raise ValueError(error_message or "Gemini API call failed.")

    response_text = extract_response(response_data)
    if not response_text:
        raise ValueError("Gemini API did not provide an answer.")

    return response_text
