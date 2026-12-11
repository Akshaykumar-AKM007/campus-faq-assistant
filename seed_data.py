from datetime import datetime
from database import get_connection, init_db

SAMPLE_FAQS = [
    (
        "What documents are required for first-year undergraduate admission?",
        "Students must submit original 10th and 12th marks cards, Transfer Certificate, Study Certificate, three passport-size photographs, and a government-issued photo ID at the Admissions Office.",
        "Admissions",
    ),
    (
        "Where is the Admissions Office located and what are its working hours?",
        "The Admissions Office is in the Administrative Block, Ground Floor (Room A-102). It operates Monday to Friday from 9:30 AM to 4:30 PM and Saturday from 9:30 AM to 1:00 PM.",
        "Admissions",
    ),
    (
        "What is the minimum attendance requirement to appear for semester exams?",
        "Students must maintain at least 85% attendance in each subject to be eligible for semester-end examinations. Medical condonation up to 10% may be granted only with verified hospital documentation and Dean approval.",
        "Academics",
    ),
    (
        "How can students apply for a Bonafide Certificate?",
        "Fill out the Bonafide Request Form at the Academic Section counter with a copy of your college ID card. Certificates are issued within two working days.",
        "Academics",
    ),
    (
        "How do students download their semester examination hall ticket?",
        "Hall tickets are published on the Student Exam Portal five days before the first exam. Students must print the hall ticket and carry it along with their college ID card to the exam hall.",
        "Examination",
    ),
    (
        "What is the procedure for exam answer script revaluation?",
        "Students can apply for photocopy and revaluation online through the Exam Portal within 7 calendar days of result publication. Revaluation results are typically announced within 3 weeks.",
        "Examination",
    ),
    (
        "What are the central library timings?",
        "The Central Library is open Monday to Saturday from 8:00 AM to 8:00 PM. During semester examinations, the reading hall remains open until 10:00 PM. The library is closed on Sundays and public holidays.",
        "Library",
    ),
    (
        "How many books can a student borrow from the library and for how long?",
        "Undergraduate students may borrow up to 4 books at a time for a period of 14 days. A late fine of Rs. 2 per day per book applies after the due date.",
        "Library",
    ),
    (
        "How can students contact the Placement Cell?",
        "The Training and Placement Cell is located on the 2nd Floor of the Seminar Block. You can reach them via email at placements@campus.edu or visit between 10:00 AM and 4:00 PM on weekdays.",
        "Placement",
    ),
    (
        "When does campus placement registration begin for students?",
        "Placement registration opens at the start of the 6th semester through the Placement Portal. Students must maintain no active backlogs and attend the mandatory resume workshop to participate.",
        "Placement",
    ),
    (
        "How do students get campus Wi-Fi login credentials?",
        "Visit the IT Helpdesk in Block C (Room C-204) with your college ID card to activate your campus Wi-Fi username and password. Each student is allowed up to two registered devices.",
        "Facilities",
    ),
    (
        "Where is the campus medical center and when is a doctor available?",
        "The Campus Health Center is located near the Main Sports Ground. A qualified nurse is on duty from 8:30 AM to 5:30 PM on working days, and a visiting doctor is available from 10:00 AM to 2:00 PM.",
        "Facilities",
    ),
]


def seed_database() -> int:
    init_db()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inserted = 0
    with get_connection() as conn:
        for question, answer, category in SAMPLE_FAQS:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO faq (question, answer, category, last_updated)
                VALUES (?, ?, ?, ?)
                """,
                (question, answer, category, timestamp),
            )
            inserted += cursor.rowcount
        conn.commit()
    return inserted


if __name__ == "__main__":
    count = seed_database()
    print(f"Database initialized. Added {count} new sample FAQ records.")