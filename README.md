# Campus FAQ Assistant

An AI-assisted Streamlit web application that answers student campus queries strictly from an approved SQLite knowledge base, demonstrating grounded prompt engineering and safe abstention on unknown questions.

## Features
- **Add FAQ Knowledge (Admin):** Add approved Q&A records by category with input and duplicate validation.
- **View & Filter FAQs:** Browse stored records, filter by category, search keywords, or delete outdated entries.
- **Grounded Q&A Assistant:** Matches natural-language student queries via keyword/similarity retrieval and formats concise responses using a strict system prompt.
- **Mock Response Mode:** Clearly labeled offline mode ensures full testability without an external LLM API key.
- **Safe Abstention:** Queries below the similarity threshold return *"I could not find an approved answer. Please contact the college office."* without fabricating policies.

## Tech Stack
- Python 3.10+
- Streamlit
- SQLite (`campus_faq.db`)
- `python-dotenv`, `requests`

## Setup & Run Instructions
1. Clone the repository and enter the project folder.
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   .\venv\Scripts\Activate.ps1   # Windows
   source venv/bin/activate      # macOS/Linux