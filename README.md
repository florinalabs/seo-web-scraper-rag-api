# SEO Web Scraper API + RAG

An AI-powered SEO analysis API built with **FastAPI**, **Ollama**, **Qwen**, **EmbeddingGemma**, and **Qdrant**.

The application securely scrapes a webpage, extracts SEO signals, calculates a deterministic SEO score, retrieves relevant SEO knowledge from a vector database, and uses a local LLM to generate grounded recommendations.

## What We Built

```text
URL
 ↓
FastAPI
 ↓
ScraperService
 ↓
HTML / SEO facts
 ↓
SEOService
 ↓
SEO score + detected issues
 ↓
RetrievalService
 ↓
EmbeddingGemma
 ↓
Qdrant vector search
 ↓
Relevant SEO knowledge
 ↓
AIService
 ↓
Qwen
 ↓
Pydantic validation
 ↓
Structured SEO recommendations
```

## Main Features

- FastAPI REST API
- Secure webpage scraping with HTTPX and BeautifulSoup
- SSRF protection and redirect validation
- Deterministic SEO scoring
- Title, meta description, heading, canonical, image, content, and link analysis
- Local LLM generation through Ollama
- Embeddings through EmbeddingGemma
- Qdrant vector database
- Retrieval-Augmented Generation (RAG)
- Per-issue semantic retrieval
- Structured LLM output with Pydantic
- Deterministic ownership of SEO issue text
- AI/RAG error handling
- SEO unit tests with pytest
- Podman / podman-compose development environment

## Tech Stack

### Backend

- Python
- FastAPI
- Pydantic
- HTTPX
- BeautifulSoup
- lxml

### AI / RAG

- Ollama
- Qwen `qwen3.5:4b`
- EmbeddingGemma
- Qdrant

### Infrastructure / Testing

- Podman
- podman-compose
- pytest

## Project Structure

```text
seo-web-scraper-api/
├── app/
│   ├── api/
│   │   └── v1/
│   │       └── analyze.py
│   ├── core/
│   │   ├── config.py
│   │   └── exceptions.py
│   ├── prompts/
│   │   └── seo.py
│   ├── rag/
│   │   ├── __init__.py
│   │   └── ingest.py
│   ├── schemas/
│   │   └── seo.py
│   ├── services/
│   │   ├── ai_service.py
│   │   ├── embedding_service.py
│   │   ├── retrieval_service.py
│   │   ├── scraper_service.py
│   │   ├── seo_service.py
│   │   ├── url_validator_service.py
│   │   └── vector_store_service.py
│   └── main.py
├── knowledge/
│   └── seo/
│       ├── canonical-urls.md
│       ├── content-quality.md
│       ├── headings.md
│       ├── image-alt-text.md
│       ├── internal-links.md
│       ├── meta-descriptions.md
│       └── title-tags.md
├── tests/
│   └── test_seo_service.py
├── Containerfile
├── compose.yml
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## How the SEO Analysis Works

The scraper collects structured page information such as:

- HTTP status
- title
- meta description
- H1 / H2 / H3 headings
- canonical URL
- robots directives
- visible word count
- image count and missing alt attributes
- internal and external links

`SEOService` then applies deterministic scoring rules.

Examples:

```text
Missing title                  → score penalty
Short/long title               → score penalty
Missing meta description       → score penalty
Short/long meta description    → score penalty
Missing H1                     → score penalty
Multiple H1 elements           → score penalty
Missing canonical URL          → score penalty
Missing image alt text         → score penalty
Low textual content            → score penalty
No internal links              → score penalty
```

The SEO score starts at `100`, is reduced based on detected issues, and never goes below `0`.

## How the RAG Pipeline Works

RAG means:

```text
Retrieval
+
Augmented Prompt
+
Generation
```

### 1. Detect an SEO issue

```text
Page is missing a meta description.
```

### 2. Create an embedding

```text
SEO issue
   ↓
EmbeddingGemma
   ↓
[0.021, -0.103, 0.078, ...]
```

### 3. Retrieve relevant knowledge

```text
"Page is missing a meta description."
             ↓
           Qdrant
             ↓
meta-descriptions.md
```

Each SEO issue is searched separately to improve retrieval precision.

### 4. Augment the prompt

The detected issue and the retrieved SEO knowledge are added to the prompt.

### 5. Generate the recommendation

```text
Detected SEO issue
        +
Retrieved SEO knowledge
        ↓
      Qwen
        ↓
SEO recommendation
```

## Deterministic Issue Ownership

The LLM does not control the authoritative SEO issue text.

The application owns the issue:

```text
SEOService
   ↓
"Title may be too short."
```

Qwen generates only the recommendation. Python combines the original issue with the generated recommendation:

```json
{
  "issue": "Title may be too short.",
  "recommendation": "Use a more descriptive title that accurately represents the page."
}
```

This prevents the model from accidentally rewriting deterministic application data.

## Knowledge Base

The current RAG knowledge base contains:

```text
canonical-urls.md
content-quality.md
headings.md
image-alt-text.md
internal-links.md
meta-descriptions.md
title-tags.md
```

The documents are chunked, embedded, and stored in Qdrant.

## Knowledge Ingestion

Run ingestion after creating or changing knowledge documents:

```bash
podman compose exec api python -m app.rag.ingest
```

The flow is:

```text
Markdown documents
      ↓
chunking
      ↓
EmbeddingGemma
      ↓
embedding vectors
      ↓
Qdrant
```

The ingestion process uses deterministic point IDs so re-running ingestion updates the same chunks instead of continually creating duplicates.

## Security

### SSRF Protection

`URLValidatorService` blocks unsafe destinations such as:

- localhost
- loopback addresses
- private network addresses
- link-local addresses
- reserved/non-public IPs
- URLs containing credentials
- unsupported URL schemes

Redirect targets are also validated before being followed.

Example:

```bash
curl -i -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"url":"http://127.0.0.1:8000"}'
```

Example response:

```json
{
  "error": "unsafe_url",
  "detail": "Access to non-public IP address 127.0.0.1 is not allowed."
}
```

## Error Handling

The application uses custom domain exceptions for scraper, AI, and RAG failures.

```text
Unsafe URL             → 400
Website timeout        → 504
Website connection     → 502
Bad website HTTP       → 502

Ollama unavailable     → 503
AI timeout             → 504
Invalid AI response    → 502

RAG retrieval failure  → 502
Embedding failure      → 503
Vector store failure   → 503
```

## Environment Variables

Create `.env` from `.env.example`.

Example:

```env
OLLAMA_BASE_URL=http://host.containers.internal:11434
OLLAMA_MODEL=qwen3.5:4b
OLLAMA_EMBEDDING_MODEL=embeddinggemma

QDRANT_URL=http://qdrant:6333
QDRANT_COLLECTION=seo_knowledge
```

Do **not** commit the real `.env` file.

## Local AI Models

Pull the models used by the application:

```bash
ollama pull qwen3.5:4b
ollama pull embeddinggemma
```

## Start the Application

```bash
podman compose up -d --build
```

Check services:

```bash
podman compose ps
```

Expected:

```text
seo-web-scraper-api
seo-qdrant
```

## Ingest the Knowledge Base

```bash
podman compose exec api python -m app.rag.ingest
```

## API Usage

Analyze a webpage:

```bash
curl -X POST \
  http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'
```

Example response shape:

```json
{
  "url": "https://example.com/",
  "status_code": 200,
  "seo_score": 60,
  "issues": [
    "Title may be too short.",
    "Page is missing a meta description.",
    "Page does not define a canonical URL.",
    "Page has relatively little textual content.",
    "Page does not contain internal links."
  ],
  "ai": {
    "summary": "The page contains several SEO issues that should be reviewed.",
    "recommendations": [
      {
        "issue": "Title may be too short.",
        "recommendation": "Use a more descriptive title that accurately represents the page."
      }
    ],
    "sources": [
      "canonical-urls.md",
      "content-quality.md",
      "internal-links.md",
      "meta-descriptions.md",
      "title-tags.md"
    ]
  }
}
```

## API Documentation

FastAPI provides interactive API docs at:

```text
http://localhost:8000/docs
```

Health endpoint:

```text
http://localhost:8000/health
```

## Tests

Run the SEO unit tests:

```bash
podman compose exec api pytest tests/test_seo_service.py -v
```

Current result:

```text
14 passed
```

The tests cover:

- healthy page scoring
- short title
- missing title
- missing meta description
- short meta description
- missing H1
- multiple H1 elements
- missing canonical URL
- missing image alt text
- capped image-alt penalty
- low word count
- no internal links
- multiple simultaneous SEO issues
- score floor protection

Run all tests:

```bash
podman compose exec api pytest -v
```

## Development Status

### Completed

- [x] FastAPI API
- [x] Podman containerization
- [x] Web scraping
- [x] HTML parsing
- [x] SEO scoring engine
- [x] SSRF protection
- [x] Redirect SSRF validation
- [x] Scraper error handling
- [x] Ollama integration
- [x] Qwen generation
- [x] EmbeddingGemma embeddings
- [x] Qdrant vector database
- [x] SEO knowledge base
- [x] Knowledge ingestion
- [x] Deterministic Qdrant IDs
- [x] Semantic retrieval
- [x] Per-issue retrieval
- [x] RAG prompting
- [x] Structured AI output
- [x] Recommendation validation
- [x] Deterministic issue ownership
- [x] Summary fallback
- [x] API-level AI/RAG exception handling
- [x] SEO unit tests

### Possible Future Improvements

- [ ] URL validator / SSRF tests
- [ ] Retrieval tests
- [ ] AI service tests
- [ ] Full API integration tests
- [ ] RAG evaluation dataset
- [ ] Retrieval score thresholds
- [ ] Logging and observability
- [ ] CI/CD
- [ ] Authentication
- [ ] Rate limiting
- [ ] PostgreSQL scan history
- [ ] Background crawl jobs
- [ ] Multi-page site crawling
- [ ] Frontend SEO dashboard

## Engineering Concepts Practiced

- layered backend architecture
- async HTTP programming
- service separation
- Pydantic schemas
- application/domain exceptions
- SSRF defense
- deterministic business logic
- vector embeddings
- semantic similarity search
- vector databases
- Retrieval-Augmented Generation
- prompt separation
- structured LLM output
- LLM output validation
- deterministic vs generative data ownership
- containerized development
- automated unit testing

## Before Pushing to GitHub

Run:

```bash
git status
```

Make sure `.env` is **not** tracked.

Your `.gitignore` should include at least:

```gitignore
.env
__pycache__/
*.py[cod]
.pytest_cache/
.venv/
venv/
.DS_Store
```

Keep `.env.example` in the repository so other developers know which environment variables are required.

## License

Add a license of your choice if this repository will be public.
