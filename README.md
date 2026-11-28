# Scheme Compass Maharashtra · योजना दिशा

A localhost welfare-scheme discovery prototype for Maharashtra. The catalogue includes 20 Maharashtra schemes and 14 central schemes available to Maharashtra residents. The interface, scheme summaries, screening and recommendations are available in Marathi, Hindi and English. Marathi is the default.

## Start the app on Windows x64

1. Extract the project ZIP if you downloaded it.
2. In the extracted project folder, double-click **Start Scheme Compass.cmd**.
3. Wait for **Scheme Compass is ready**. Keep the console open and go to [the local app](http://127.0.0.1:8020/).
4. Press **Ctrl+C** in the launcher console when finished.

First run on another PC needs internet to download the Python environment, the Qwen model, and the multilingual embedding model. After setup, the catalogue, recommendations, screening, and assistant run locally. Opening official references needs internet. The launcher starts FastAPI on port 8020 and llama.cpp on port 8767. Both bind to loopback. If either port is in use, the launcher accepts `-Port` and `-ModelPort` in `scripts/Launch.ps1`.

## Pages

| Page | What it does |
| --- | --- |
| `/` | Overview and entry points |
| `/schemes` | Keyword search plus Maharashtra, central and category filters |
| `/schemes/{id}` | Benefits, screening criteria, application and document guidance, official source and review date |
| `/profile` | Save an optional name, district, age, income band, applicant details and interests in this browser, then get recommendations |
| `/eligibility` | Check a chosen scheme one condition at a time |
| `/assistant` | Questions, generated answers where supported, cited excerpts and cosine similarity |
| `/api/health` | Live app, scheme and vector index counts |

## Viva demo

1. Start on the home page and switch to Marathi or Hindi. Open **Schemes** and choose the Maharashtra filter.
2. Open **My profile**. Enter Nashik, age 68, and choose farming and pensions. Save. The profile should suggest entries such as Mukhyamantri Vayoshree, Shravanbal, PM-KISAN and Namo Shetkari. Reload to show that it stays saved.
3. Open **Ask a question** and run the PM-KISAN example. Open the official link and the retrieved passages. Ask the Ujjwala deadline question to see how the app handles an unverified date.
4. Open Ujjwala in **Check eligibility**. Answer Yes for the age/applicant and declaration criteria, then try No for the condition that there is no existing LPG connection. Show the unmet condition.
5. Open [index status](http://127.0.0.1:8020/api/health) for the scheme, chunk and embedding counts.

## Project layout

```text
backend/
  main.py                 FastAPI routes
  catalogue.py            Source records, localization, profile rules
  index.py                Chunking, embeddings and SQLite vector search
  rag.py                  Query routing, evidence and Qwen integration
data/schemes/
  state-*.json            Maharashtra records grouped by topic
  central-*.json          Central records grouped by topic
frontend/
  index.html, styles.css  Shared responsive page shell
  app.js, core.js         Routes, navigation and shared browser code
  i18n/                   English, Hindi and Marathi interface messages
  pages/                  Catalogue, profile, eligibility and assistant
scripts/
  Launch.ps1, launch.py   Windows setup and local service launcher
  smoke_test.py           Standard-library checks against a running instance
requirements.txt          Python dependency pins
```

## Data and RAG

Each record contains an ID, government scope, category, official source, review date, translated benefits, criteria and application guidance. These are manually maintained summaries. Match the same criteria in the same order in all three languages. Edit the appropriate JSON file to update the catalogue. At startup the backend fingerprints the records and rebuilds the index if they changed.

The app creates topic-aware chunks of up to 100 words with 18 words of overlap where needed. A local multilingual MiniLM encoder generates 384-dimensional vectors. SQLite with sqlite-vec ranks passages by cosine similarity in the selected language. Local Qwen can generate an answer from those passages. Answers are checked for valid citations and figures. The interface can show localized evidence directly if generation is unavailable or the answer cannot be checked.

Profile suggestions use interests and selected criteria such as age and income when relevant. The district is saved for context. The current catalogue does not implement district-specific programmes. The saved profile can be cleared from its page. The official department decides final eligibility. This curated catalogue covers selected schemes and links to official portals for additional programmes.

## Put it on GitHub

Create a repository using the extracted project folder as its root. Commit the code, JSON catalogue, translations, README and launcher. The included `.gitignore` excludes the runtimes, database, downloaded models, logs and Python caches. All runtime assets are set up locally by the launcher.

