# LearnLens — Personalized AI Tutor

**LearnLens** is an AI-powered personalized tutoring platform designed for self-learners. It assesses a learner's existing knowledge, builds an individualized learning path, teaches concepts using relevant learning resources, and adapts future lessons based on quiz performance.

## Overview

Traditional learning platforms often deliver the same content to every learner, regardless of their existing knowledge or learning progress.

LearnLens addresses this by creating an adaptive learning experience that continuously evaluates and updates a learner's knowledge profile.

## Key Features

- **Diagnostic Assessment:** Evaluates existing knowledge before starting a learning journey.
- **Personalized Learning Paths:** Organizes topics according to the learner's knowledge gaps and mastery.
- **RAG-Based Learning:** Retrieves relevant information from built-in knowledge sources and learner-provided materials.
- **Multiple Content Sources:** Supports PDF, TXT, and YouTube caption ingestion.
- **AI-Powered Teaching:** Generates context-aware lessons based on retrieved learning material.
- **Grounding Verification:** Checks generated lessons against retrieved context, with human review when required.
- **Interactive Assessments:** Generates quizzes and evaluates answers with partial-credit scoring.
- **Adaptive Learner Profiles:** Tracks mastery, strengths, and knowledge gaps to guide subsequent lessons.

## Learning Workflow

```mermaid
flowchart TD
    A[Learning Goal] --> B[Diagnostic Assessment]
    B --> C[Learner Profile]
    C --> D[Personalized Learning Path]
    D --> E[RAG Retrieval]
    E --> F[AI Teaching]
    F --> G[Grounding Verification]
    G --> H[Lesson Checkpoint]
    H --> I[Practice Quiz]
    I --> J[Answer Evaluation]
    J --> K[Update Learner Profile]
    K --> D
```

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Workflow Orchestration | LangGraph, LangChain |
| LLM Providers | Google Gemini, OpenRouter |
| Retrieval | ChromaDB, Sentence Transformers |
| Database | SQLite, SQLAlchemy |
| Validation | Pydantic |

## Project Structure

```text
LearnLens/
├── backend/
│   ├── api/
│   ├── db/
│   ├── graph/
│   ├── ingestion/
│   ├── learner/
│   ├── llm/
│   ├── rag/
│   ├── sources/
│   └── app.py
│
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── data/
│   └── sample/
│
├── .env.example
├── .gitignore
└── requirements.txt
```

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- Gemini API key
- OpenRouter API key (optional fallback)

### 1. Clone the Repository

```bash
git clone https://github.com/Yashk778/LearnLens.git
cd LearnLens
```

### 2. Backend Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the following variables:

```env
LLM_API_KEY=your_gemini_api_key
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=openrouter/free
DATABASE_URL=your_database_url
VITE_API_BASE_URL=your_backend_url
```

Never commit your actual `.env` file or API keys.

### 4. Start the Backend

From the project root:

```bash
python -m uvicorn app:app --app-dir backend --reload
```

### 5. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL provided by Vite in your browser.

## Development Status

LearnLens is under active development. Its core personalized tutoring workflow, RAG integration, learner assessment, adaptive learning path, and profile management have been implemented. Further improvements to reliability, evaluation, and learning capabilities are ongoing.

## Future Enhancements

- Improved learner performance analytics.
- More learning resource formats and ingestion capabilities.
- Enhanced retrieval and response evaluation.
- More robust LLM provider reliability and fallback handling.
- Expanded adaptive learning strategies.

---

**LearnLens — Learn at your own pace, with a tutor that adapts to you.**