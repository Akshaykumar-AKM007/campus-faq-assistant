import re
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Set, Tuple

STOPWORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "college",
    "campus", "do", "does", "for", "from", "get", "have", "how", "i",
    "in", "is", "it", "many", "me", "my", "of", "on", "or", "please",
    "student", "students", "tell", "the", "their", "there", "to", "what",
    "when", "where", "which", "who", "with", "you", "your",
}

SYNONYMS: Dict[str, str] = {
    "timings": "hours",
    "timing": "hours",
    "open": "hours",
    "close": "hours",
    "schedule": "hours",
    "admit": "hall",
    "exams": "exam",
    "examination": "exam",
    "examinations": "exam",
    "internet": "wifi",
    "wi": "wifi",
    "fi": "wifi",
    "clinic": "medical",
    "hospital": "medical",
    "health": "medical",
    "recheck": "revaluation",
    "jobs": "placement",
    "placements": "placement",
    "recruiting": "placement",
    "borrow": "books",
    "issue": "books",
}


def normalize_token(token: str) -> str:
    token = token.lower()
    if token in SYNONYMS:
        return SYNONYMS[token]
    if len(token) > 5 and token.endswith("ing"):
        token = token[:-3]
    elif len(token) > 5 and token.endswith("es"):
        token = token[:-2]
    elif len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
        token = token[:-1]
    return SYNONYMS.get(token, token)


def extract_tokens(text: str) -> Set[str]:
    raw_words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return {
        normalize_token(w)
        for w in raw_words
        if w not in STOPWORDS and len(w) > 1
    }


def score_faq(user_query: str, faq: Dict) -> float:
    """Compute a combined relevance score in [0.0, 1.0]."""
    query_tokens = extract_tokens(user_query)
    if not query_tokens:
        return 0.0

    faq_q_tokens = extract_tokens(f"{faq['question']} {faq['category']}")
    faq_a_tokens = extract_tokens(faq["answer"])

    q_matches = query_tokens & faq_q_tokens
    a_matches = query_tokens & faq_a_tokens
    all_matches = q_matches | a_matches

    seq_ratio = SequenceMatcher(
        None, user_query.lower().strip(), faq["question"].lower().strip()
    ).ratio()

    # Prevent random character similarity from triggering false matches
    if not all_matches:
        return round(seq_ratio * 0.20, 4)

    q_overlap = len(q_matches) / len(query_tokens)
    a_overlap = len(a_matches) / len(query_tokens)

    score = (0.55 * q_overlap) + (0.25 * a_overlap) + (0.20 * seq_ratio)
    return round(min(score, 1.0), 4)


def retrieve_best_faq(
    user_query: str, faqs: List[Dict], threshold: float = 0.30
) -> Tuple[Optional[Dict], float, List[Tuple[Dict, float]]]:
    """Return (best_faq_or_None, best_score, top_3_ranked_candidates)."""
    if not user_query.strip() or not faqs:
        return None, 0.0, []

    scored = [(faq, score_faq(user_query, faq)) for faq in faqs]
    scored.sort(key=lambda item: item[1], reverse=True)

    best_faq, best_score = scored[0]
    if best_score < threshold:
        return None, best_score, scored[:3]
    return best_faq, best_score, scored[:3]