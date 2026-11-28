# Scheme Compass Maharashtra

Scheme Compass Maharashtra is a multilingual web application prototype for discovering welfare schemes available to Maharashtra residents. The catalogue includes **34 programmes**, comprising 20 Maharashtra state schemes and 14 central government schemes. Users can browse the catalogue, receive profile-based recommendations, check eligibility conditions, and ask questions with answers grounded in source material.

The application runs locally on Windows. The interface, scheme summaries, eligibility checklists, and retrieved evidence are available in Marathi, Hindi, and English. Marathi is the default language.

## Features

| Feature | Description |
| --- | --- |
| Scheme catalogue | Search by name or keyword and filter by government scope and category. |
| Scheme details | Review benefits, eligibility conditions, application guidance, source review dates, and official links. |
| Profile recommendations | Save optional details such as age, income band, and interests in the current browser. The application uses these details to suggest relevant schemes. |
| Eligibility screening | Answer a scheme-specific checklist and see which conditions are met, unmet, or require confirmation. |
| Question answering | Search the indexed scheme material and receive a generated answer with citations when supported. Retrieved passages remain available when generation cannot be verified. |

## Technology stack

| Layer | Technology | Rationale |
| --- | --- | --- |
| Frontend | HTML, CSS, and JavaScript modules | Provides responsive pages, forms, and navigation without a frontend build step. |
| Localization and profile storage | JSON translation files, the browser's `Intl` API, and `localStorage` | Keeps translations editable, formats dates and numbers by language, and preserves the profile in the current browser. |
| Backend | Python 3.12, FastAPI, Pydantic, and Uvicorn | Provides local HTTP endpoints with input validation for the catalogue, recommendations, eligibility, and question answering. |
| Scheme data | Structured JSON records | Keeps the translated summaries, screening criteria, and official references easy to review and version. |
| Vector search | SQLite and `sqlite-vec` | Persists the vector index in a local database and supports cosine similarity search. |
| Embeddings | Multilingual MiniLM with FastEmbed and ONNX Runtime | Creates 384-dimensional vectors for English, Hindi, and Marathi text on a local CPU. |
| Answer generation | Qwen2.5-0.5B-Instruct via `llama.cpp` | Generates answers from retrieved context using a compact local model. |
| Setup | PowerShell, Python, and `uv` | Prepares the Windows runtime and starts the application and model services from one launcher. |

## Architecture

```text
Scheme records → Topic-based chunks → Multilingual embeddings → SQLite vector index

Question → FastAPI → Query embedding → Cosine similarity search
         → Retrieved passages → Local Qwen model → Answer and citations

Profile or checklist → FastAPI → Deterministic rules → Recommendations or screening result
```

At startup, FastAPI loads the scheme records and checks whether their contents have changed. When a rebuild is needed, the app splits the records by topic and uses windows of up to 100 words with 18 words of overlap for longer sections. The current catalogue produces **504 indexed passages and embeddings**.

For a question, the backend embeds the query, retrieves passages in the selected language, and sends the question and evidence to the local model. It checks that citation references are valid and that numerical figures in generated claims occur in the cited evidence. The interface displays the passages and official links so users can inspect the basis for an answer.

Profile recommendations use structured rules based on interests and applicable facts such as age and income band. Eligibility screening evaluates a selected scheme condition by condition. The browser retains the saved profile, and relevant fields are sent to the local API when recommendations are requested.

## Run locally

### Requirements

- Windows x64
- Internet access for the initial dependency and model downloads

### Start the application

1. Clone the repository or extract the project ZIP.
2. Double-click **`Start Scheme Compass.cmd`** in the project folder.
3. Wait for **Scheme Compass is ready**, then open [the local application](http://127.0.0.1:8020/).
4. Keep the launcher window open while using the application. Press **Ctrl+C** in that window to stop the services.

FastAPI listens on port `8020` and the local model service listens on port `8767`. Both bind to the loopback interface. After the initial setup, the application can run offline. Official reference links require internet access.

## API and verification

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | Reports catalogue and vector index counts and model configuration. |
| `GET /api/schemes?language=mr` | Returns the catalogue in the requested language. |
| `GET /api/schemes/{scheme_id}` | Returns details for an individual scheme. |
| `POST /api/recommendations` | Returns schemes suggested for the supplied profile. |
| `POST /api/eligibility/{scheme_id}` | Evaluates the answers for a scheme's eligibility checklist. |
| `POST /api/ask` | Retrieves evidence and returns a cited answer or an evidence status. |

With the application running, use its [health endpoint](http://127.0.0.1:8020/api/health) or run the smoke test with a Python interpreter.

```powershell
python scripts/smoke_test.py
```

The smoke test checks the multilingual catalogue, profile recommendations, eligibility outcomes, cited retrieval, and handling of an unverified deadline.

## Repository structure

```text
backend/
  main.py             FastAPI routes and validation
  catalogue.py        Scheme records and recommendation rules
  index.py            Chunking, embeddings, and vector search
  rag.py              Retrieval, generation, and citation checks
data/
  schemes/            State and central scheme records by topic
frontend/
  index.html          Shared page shell
  styles.css          Responsive styles
  app.js, core.js     Navigation and shared browser logic
  i18n/               English, Hindi, and Marathi interface text
  pages/              Catalogue, profile, eligibility, and assistant
scripts/
  Launch.ps1          Windows setup
  launch.py           Local service management
  smoke_test.py       Integration checks for a running instance
requirements.txt      Python dependency versions
```

## Data and scope

The catalogue contains selected statewide and national programmes. Each record includes an official reference and a review date. To update the catalogue, edit the relevant record in `data/schemes/`, keep the eligibility criteria aligned across languages, and restart the application. Scheme terms can change, and final eligibility is determined by the responsible government authority.

## Team and workstream ownership

| Team member | Roll number | Role and workstream |
| --- | --- | --- |
| **Vedansh Singh Thakur** | `125103021` | **Team Leader**. Project coordination, system architecture, FastAPI integration, and the RAG pipeline covering embeddings, vector retrieval, and local model integration. |
| **Akshat Meena** | `125103023` | **Frontend and Localization**. Responsive page layouts, catalogue search and filters, profile interface, and Marathi, Hindi, and English navigation and content presentation. |
| **Aditya Rana** | `125103024` | **Scheme Data and Quality Assurance**. Official-source review, catalogue and eligibility criteria maintenance, verification of recommendations and citations, and end-to-end testing. |

