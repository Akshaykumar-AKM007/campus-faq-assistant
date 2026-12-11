import os
from typing import Dict, Optional
import requests
from dotenv import load_dotenv

load_dotenv()

SAFE_FALLBACK_MESSAGE = (
    "I could not find an approved answer. Please contact the college office."
)

SYSTEM_PROMPT = f"""You are the official Campus FAQ Assistant for college students.
Follow these strict rules:
1. Answer ONLY using the Approved FAQ Context provided in the user prompt.
2. Keep the answer polite, clear, and concise (2 to 4 sentences).
3. NEVER invent dates, fees, policies, phone numbers, emails, or exceptions not present in the context.
4. If the Approved FAQ Context is empty or does not directly answer the question, reply with this exact sentence and nothing else:
"{SAFE_FALLBACK_MESSAGE}"
"""


def build_user_prompt(student_question: str, matched_faq: Optional[Dict]) -> str:
    if not matched_faq:
        context_block = "APPROVED FAQ CONTEXT: None found."
    else:
        context_block = (
            f"APPROVED FAQ CONTEXT:\n"
            f"- Category: {matched_faq['category']}\n"
            f"- Official Question: {matched_faq['question']}\n"
            f"- Official Answer: {matched_faq['answer']}\n"
            f"- Last Updated: {matched_faq['last_updated']}"
        )

    return (
        f"{context_block}\n\n"
        f"STUDENT QUESTION:\n{student_question.strip()}\n\n"
        f"Provide a concise, friendly response strictly grounded in the approved FAQ context."
    )


def get_active_provider() -> str:
    if os.getenv("GEMINI_API_KEY", "").strip():
        return "Gemini API"
    if os.getenv("LLM_API_KEY", "").strip():
        return "OpenAI-Compatible API"
    return "Mock Response Mode"


def _call_gemini(user_prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 250},
    }
    resp = requests.post(url, params={"key": api_key}, json=payload, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def _call_openai_compatible(user_prompt: str) -> str:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv(
        "LLM_BASE_URL", "https://api.openai.com/v1/chat/completions"
    ).strip()
    model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 250,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    resp = requests.post(base_url, headers=headers, json=payload, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


def _mock_response(matched_faq: Optional[Dict]) -> str:
    if not matched_faq:
        return SAFE_FALLBACK_MESSAGE
    return (
        f"Here is the approved campus information under **{matched_faq['category']}**:\n\n"
        f"{matched_faq['answer']}"
    )


def generate_faq_answer(
    student_question: str,
    matched_faq: Optional[Dict],
    force_mock: bool = False,
) -> Dict[str, str]:
    """Generate a grounded answer and return metadata for prompt inspection."""
    user_prompt = build_user_prompt(student_question, matched_faq)

    # Hard safety gate: never let the LLM answer if retrieval found no approved match
    if matched_faq is None:
        return {
            "answer": SAFE_FALLBACK_MESSAGE,
            "mode": "Safe Abstention (No Matching FAQ)",
            "system_prompt": SYSTEM_PROMPT,
            "user_prompt": user_prompt,
            "warning": "",
        }

    provider = "Mock Response Mode" if force_mock else get_active_provider()

    if provider == "Mock Response Mode":
        return {
            "answer": _mock_response(matched_faq),
            "mode": "Mock Response Mode (Offline Safe Mode)",
            "system_prompt": SYSTEM_PROMPT,
            "user_prompt": user_prompt,
            "warning": "",
        }

    try:
        if provider == "Gemini API":
            reply = _call_gemini(user_prompt)
        else:
            reply = _call_openai_compatible(user_prompt)
        return {
            "answer": reply,
            "mode": f"Live LLM ({provider})",
            "system_prompt": SYSTEM_PROMPT,
            "user_prompt": user_prompt,
            "warning": "",
        }
    except Exception as exc:
        # Graceful fallback so the application remains usable during API outages
        return {
            "answer": _mock_response(matched_faq),
            "mode": "Mock Response Mode (Fallback after API Error)",
            "system_prompt": SYSTEM_PROMPT,
            "user_prompt": user_prompt,
            "warning": f"Live API call failed ({exc}). Automatically switched to Mock Response Mode.",
        }