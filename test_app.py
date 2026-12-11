from database import add_faq, delete_faq, get_all_faqs, init_db
from llm_service import SAFE_FALLBACK_MESSAGE, generate_faq_answer
from retrieval import retrieve_best_faq
from seed_data import seed_database


def run_tests() -> None:
    init_db()
    seed_database()
    faqs = get_all_faqs()
    assert len(faqs) >= 10, f"Expected at least 10 FAQs, found {len(faqs)}"

    # Test 1: Category filter works
    lib_faqs = get_all_faqs(category="Library")
    assert len(lib_faqs) >= 1, "Library category filter returned empty."

    # Test 2: Input validation rejects empty/short entries
    ok, _ = add_faq("", "Short", "Library")
    assert not ok, "Empty question should be rejected."

    # Test 3: Known campus questions match and answer accurately
    known_queries = [
        ("When is the central library open?", "Library"),
        ("What is the minimum attendance requirement?", "Academics"),
        ("How can I contact the placement cell?", "Placement"),
    ]
    for q, expected_cat in known_queries:
        match, score, _ = retrieve_best_faq(q, faqs)
        assert match is not None, f"Failed to match known query: {q}"
        assert match["category"] == expected_cat, (
            f"Wrong category for '{q}': got {match['category']}, expected {expected_cat}"
        )
        res = generate_faq_answer(q, match, force_mock=True)
        assert SAFE_FALLBACK_MESSAGE not in res["answer"]
        print(f"[PASS - KNOWN] '{q}' -> #{match['faq_id']} ({match['category']}, score={score:.2f})")

    # Test 4: Unknown questions trigger safe abstention (no hallucination)
    unknown_queries = [
        "What is the parking fee for electric scooters?",
        "What is the hostel curfew time on weekends?",
    ]
    for q in unknown_queries:
        match, score, _ = retrieve_best_faq(q, faqs)
        assert match is None, f"False positive match on unknown query: {q} (score={score})"
        res = generate_faq_answer(q, match, force_mock=True)
        assert res["answer"] == SAFE_FALLBACK_MESSAGE
        print(f"[PASS - ABSTAIN] '{q}' -> Safely declined (score={score:.2f})")

    # Test 5: Add & cleanup admin record
    ok, _ = add_faq(
        "What are the cafeteria timings?",
        "The campus cafeteria is open from 7:30 AM to 6:30 PM on working days.",
        "Facilities",
    )
    assert ok, "Valid FAQ insertion failed."
    added = [f for f in get_all_faqs("Facilities") if "cafeteria" in f["question"].lower()]
    assert len(added) == 1
    delete_faq(added[0]["faq_id"])
    print("[PASS - CRUD] Admin FAQ add and delete verified.")
    print("\nAll tests passed successfully!")


if __name__ == "__main__":
    run_tests()