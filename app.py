import streamlit as st
from database import CATEGORIES, add_faq, delete_faq, get_all_faqs, get_faq_count, init_db
from llm_service import (
    SAFE_FALLBACK_MESSAGE,
    SYSTEM_PROMPT,
    generate_faq_answer,
    get_active_provider,
)
from retrieval import retrieve_best_faq
from seed_data import seed_database

st.set_page_config(
    page_title="Campus FAQ Assistant",
    page_icon="🎓",
    layout="wide",
)

# Initialize database and seed sample records on first launch
init_db()
if get_faq_count() == 0:
    seed_database()

# Sidebar Configuration & Status
st.sidebar.title("⚙️ Assistant Controls")
detected_provider = get_active_provider()
force_mock = st.sidebar.toggle(
    "Use Mock Response Mode",
    value=(detected_provider == "Mock Response Mode"),
    help="Enable offline mock mode to test without an external LLM API key.",
)

active_mode_label = (
    "Mock Response Mode (Offline)" if force_mock else f"Live LLM ({detected_provider})"
)
st.sidebar.info(f"**Active Mode:** {active_mode_label}")

threshold = st.sidebar.slider(
    "Match Confidence Threshold",
    min_value=0.15,
    max_value=0.65,
    value=0.30,
    step=0.05,
    help="Questions scoring below this threshold trigger safe abstention.",
)

st.sidebar.divider()
st.sidebar.metric("Total Approved FAQs", get_faq_count())

if st.sidebar.button("Load / Restore Sample FAQs"):
    added = seed_database()
    st.sidebar.success(f"Checked sample data ({added} new records added).")

with st.sidebar.expander("View Active System Prompt"):
    st.code(SYSTEM_PROMPT, language="text")

# Main Header
st.title("🎓 Campus FAQ Assistant")
st.caption(
    "Grounded campus Q&A powered by SQLite knowledge retrieval and prompt-controlled LLM responses."
)

tab_ask, tab_view, tab_admin = st.tabs(
    ["💬 Ask a Question", "📚 View & Filter FAQs", "➕ Add FAQ Knowledge (Admin)"]
)

# ---------------------------------------------------------
# TAB 1: ASK A QUESTION (Features 3, 4 & 5)
# ---------------------------------------------------------
with tab_ask:
    st.subheader("Ask a Campus Question")
    st.write("Try a sample question or type your own below:")

    col1, col2, col3, col4 = st.columns(4)
    sample_queries = [
        ("Library hours?", "When is the central library open?"),
        ("Attendance rule?", "What is the minimum attendance required for exams?"),
        ("Unknown: Scooter parking", "What is the parking fee for electric scooters?"),
        ("Unknown: Hostel curfew", "What is the hostel curfew time on weekends?"),
    ]
    for col, (label, q_text) in zip([col1, col2, col3, col4], sample_queries):
        if col.button(label, use_container_width=True):
            st.session_state["student_query"] = q_text

    user_question = st.text_input(
        "Enter your question:",
        key="student_query",
        placeholder="e.g., How can I contact the placement cell?",
    )

    if st.button("Ask Assistant", type="primary"):
        if not user_question.strip():
            st.warning("Please enter a valid question before submitting.")
        else:
            all_faqs = get_all_faqs()
            matched_faq, score, top_candidates = retrieve_best_faq(
                user_question, all_faqs, threshold=threshold
            )
            result = generate_faq_answer(
                user_question, matched_faq, force_mock=force_mock
            )

            if result["warning"]:
                st.warning(result["warning"])

            st.markdown("### Assistant Response")
            if matched_faq is None:
                st.error(result["answer"])
                st.caption(
                    f"Mode: {result['mode']} | Top similarity score: {score:.2f} (below threshold {threshold:.2f})"
                )
            else:
                st.success(result["answer"])
                st.caption(
                    f"Mode: {result['mode']} | Matched Category: **{matched_faq['category']}** "
                    f"| FAQ ID: #{matched_faq['faq_id']} | Match Score: {score:.2f}"
                )

            with st.expander("🔍 Inspect Prompt Engineering & Retrieval Details"):
                st.markdown("**Top Retrieval Candidates**")
                for cand, cand_score in top_candidates:
                    st.write(
                        f"- `Score {cand_score:.2f}` | **[{cand['category']}]** {cand['question']}"
                    )
                st.markdown("**System Prompt Sent**")
                st.code(result["system_prompt"], language="text")
                st.markdown("**User Prompt + Grounded Context Sent**")
                st.code(result["user_prompt"], language="text")

# ---------------------------------------------------------
# TAB 2: VIEW & FILTER FAQs (Feature 2)
# ---------------------------------------------------------
with tab_view:
    st.subheader("Approved Campus FAQ Knowledge Base")
    filter_col, search_col = st.columns([1, 2])
    selected_category = filter_col.selectbox(
        "Filter by Category", options=["All"] + CATEGORIES
    )
    keyword_filter = search_col.text_input(
        "Search within listed FAQs", placeholder="Type a keyword (e.g., library, exam)..."
    )

    records = get_all_faqs(category=selected_category)
    if keyword_filter.strip():
        kw = keyword_filter.strip().lower()
        records = [
            r
            for r in records
            if kw in r["question"].lower() or kw in r["answer"].lower()
        ]

    st.write(f"Showing **{len(records)}** FAQ record(s).")

    if not records:
        st.info("No FAQ records match the selected filter.")
    else:
        st.dataframe(
            records,
            use_container_width=True,
            hide_index=True,
            column_config={
                "faq_id": "ID",
                "category": "Category",
                "question": "Question",
                "answer": "Approved Answer",
                "last_updated": "Last Updated",
            },
        )

        with st.expander("Manage / Delete an Existing Record"):
            del_id = st.number_input("Enter FAQ ID to delete", min_value=1, step=1)
            if st.button("Delete FAQ"):
                ok, msg = delete_faq(int(del_id))
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

# ---------------------------------------------------------
# TAB 3: ADD FAQ KNOWLEDGE (Feature 1)
# ---------------------------------------------------------
with tab_admin:
    st.subheader("Add New Approved FAQ")
    with st.form("add_faq_form", clear_on_submit=True):
        new_category = st.selectbox("Category", options=CATEGORIES)
        new_question = st.text_input(
            "FAQ Question",
            placeholder="e.g., What are the cafeteria operating hours?",
        )
        new_answer = st.text_area(
            "Approved Answer",
            placeholder="Enter the exact official college answer...",
            height=120,
        )
        submitted = st.form_submit_button("Save FAQ to Database", type="primary")

        if submitted:
            ok, msg = add_faq(new_question, new_answer, new_category)
            if ok:
                st.success(msg)
            else:
                st.error(msg)