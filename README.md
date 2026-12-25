# Agentic RAG

A web application for asking questions about LangGraph. It searches indexed documentation, checks whether the passages answer the question, and tries the web when it needs more evidence. If both sources fall short, it rewrites the query once before giving up.

[Run locally](#run-locally) · [API](#api) · [Architecture](#architecture) · [Routing rules](#routing-rules) · [Worked example](#worked-example) · [State contract](#state-contract) · [Verification](#verification)

## Interface

![Desktop interface with a question box, automatic routing and three suggested LangGraph questions](./docs/agentic-rag-desktop.png)

### Using the interface

- **Ask a question.** Select a suggestion to submit it immediately, or type your own. Press Enter to send and Shift+Enter for a new line.
- **Read and reuse answers.** Switch between light and dark mode, read Markdown tables and code blocks, or copy the full answer. If a request fails, edit the restored question or select **Try again**.
- **Revisit an answer.** Open **History** to view or clear up to 20 distinct answered questions in the current browser tab. Each request starts fresh, so include any context needed for a follow-up.

## Run locally

Use Python 3.12 with `uv`, Node.js 22.12 or newer, and npm. Start from the repository root in both terminals.

### 1. Prepare the Python environment

```bash
# Skip the first command if the repository already has a .venv
uv venv --python 3.12
source .venv/bin/activate
cd agentic-rag
uv pip install -r requirements.txt
```

Set these variables in `agentic-rag/.env` or export them in your shell. Keep the keys out of the frontend and version control.

```dotenv
GROQ_API_KEY=your_groq_key
PINECONE_API_KEY=your_pinecone_key
TAVILY_API_KEY=your_tavily_key
```

### 2. Build the index and start FastAPI

In the same terminal, run the following commands. Skip `python vector_store.py` if the Pinecone index is already populated and current. This command fetches the documentation, embeds it and writes records to Pinecone.

```bash
python config.py
python vector_store.py
python -m uvicorn api:app --reload
```

### 3. Start the React app

In a second terminal, run the following commands.

```bash
cd agentic-rag/frontend
npm ci
npm run dev
```

Open the URL printed by Vite, usually [localhost:5173](http://localhost:5173). Try **“What is checkpointing in LangGraph?”**

## API

The [React app](frontend/src/App.jsx) sends requests to the URL in `VITE_API_URL` (or the legacy `VITE_ASK_URL`), falling back to `/ask`. For local development, the [Vite development proxy](frontend/vite.config.js) forwards `/ask` to FastAPI at `http://127.0.0.1:8000`. For separate deployments, set `VITE_API_URL` to the full backend endpoint ending in `/ask` in the frontend build environment. Configure `CORS_ORIGINS` on the backend as a comma-separated list of frontend origins (for example, `https://your-app.azurestaticapps.net`); do not put the API URL in this CORS list.

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Check that the API is responding. This does not test external services. |
| `POST /ask` | Submit a JSON object with a `question` string and receive an `answer` string. |
| [GET /docs](http://127.0.0.1:8000/docs) | Try the endpoints in FastAPI's interactive documentation. |

Example request to exercise the document retrieval path

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is checkpointing in LangGraph?"}'
```

> **Data flow** — Groq receives the question and, during grading and generation, retrieved text. Pinecone stores text, URLs and vectors and receives query embeddings. Tavily receives the search query when the knowledge base falls short. A rewritten query may still contain details from the original question.

## Architecture

**How does the assistant decide when to keep searching?** Similarity search finds nearby passages even when none answer the question. A separate grading step checks whether the current passages contain enough information. LangGraph uses that decision to select the next action.

| Layer | Technology | Responsibility |
| --- | --- | --- |
| Interface | React, Vite | Collect questions, render Markdown and keep history in browser session storage. |
| API | FastAPI, Pydantic | Validate requests, initialize graph state and return the answer. |
| Workflow | LangGraph, LangChain | Route questions, retrieve evidence and control retries. |
| Language model | GPT-OSS-20B via Groq | Classify questions, grade evidence, rewrite queries and write replies. |
| Retrieval | Hugging Face MiniLM, Pinecone, Tavily | Embed text, search indexed documentation and retrieve web results. |

### 1. Build the knowledge base

```mermaid
flowchart LR
    A[LangGraph docs] --> B[Extract main text]
    B --> C[Split into chunks]
    C --> D[Embed on CPU]
    D --> E[(Pinecone)]
    C -->|Text and source URL| E
```

| Stage | Implementation | Design detail |
| --- | --- | --- |
| Load | [ingestion.py](ingestion.py) | Fetch the LangGraph overview, Graph API and persistence pages. Extract the HTML `main` element with Beautiful Soup. |
| Split | `RecursiveCharacterTextSplitter` | Target chunks of up to 1,000 characters with 150 characters of overlap to preserve context across boundaries. |
| Embed | [ingestion.py](ingestion.py) and [retrieval.py](retrieval.py) | Both use `sentence-transformers/all-MiniLM-L6-v2` on CPU with normalization enabled. Keep these settings aligned when changing models. |
| Store | [vector_store.py](vector_store.py) | Create `agentic-rag` if missing, using 384 dimensions, cosine similarity and AWS `us-east-1` serverless hosting. Upsert each vector with its text and source URL. |

Each record uses a positional ID such as `chunk_0`. The retriever reads the `text` metadata field as document content. The `source` field travels with the document so the answer generator can associate a passage with its URL.

### 2. Answer a question

[api.py](api.py) invokes the graph once per request. [graph.py](graph.py) wires eight nodes together and [nodes.py](nodes.py) implements their behavior. Solid arrows show fixed transitions and dashed arrows show decisions. Run `python graph.py` from this directory to regenerate the diagram.

![LangGraph workflow showing direct answers, retrieval, grading, web search, query rewriting, answer generation and fallback](workflow.png)

[llm.py](llm.py) configures a single Groq model, `openai/gpt-oss-20b`, with temperature 0, a 30-second timeout and up to two client retries. The router and grader use the Pydantic schemas in [schemas.py](schemas.py) for structured output. Rewriting and answering use text responses.

## Routing rules

The router sends greetings, thanks and simple conversation to `direct_answer`. Factual and technical questions start at `retrieve`, even when the topic falls outside the indexed documentation.

For each `/ask` request, the server terminal prints the selected route and every visited node, tagged with a unique flow ID so concurrent request logs can be followed separately. The question text is not included in the logs.

| Current evidence | Grader decision | Next node | Effect |
| --- | --- | --- | --- |
| Either source | Sufficient | `generate` | Answer from the current documents. |
| Pinecone | Insufficient | `web_search` | Search Tavily with the current query. |
| Web, no rewrite yet | Insufficient | `rewrite` | Revise the search query, increment the counter and start again at Pinecone. |
| Web, already rewritten | Insufficient | `fallback` | Return a fixed message explaining that the evidence was insufficient. |

**What gets graded?** [Pinecone retrieval](retrieval.py) requests the four most similar chunks. [Tavily search](web_search.py) requests up to three results at basic search depth. Each retrieval replaces the previous document list. The grader evaluates all passages in the current list together against the original question. An empty list fails immediately without a grading model call.

**What bounds the loop?** Starting at `retry_count = 0`, one question can trigger at most two Pinecone searches, two web searches and one rewrite. The counter tracks query rewrites. Groq's client retries are independent.

## Worked example

Suppose the user asks **“How can I resume a LangGraph thread after a restart?”** The following illustrative run shows why the graph keeps the question and search query separate.

| Step | Node | State change or decision |
| --- | --- | --- |
| 1 | `router` | Selects `knowledge_base`. The original question is also the initial search query. |
| 2 | `retrieve → grade` | The passages explain threads but omit persistence. The grader returns `False`. |
| 3 | `web_search → grade` | Web results replace the passages and still lack enough detail. |
| 4 | `rewrite` | Sets `search_query` to “LangGraph persistent checkpointer resume thread thread_id” and `retry_count` to 1. |
| 5 | `retrieve → grade` | The new passages cover persistence and thread identity. The grader returns `True`. |
| 6 | `generate` | Answers the original question using the second Pinecone result set. The graph records `source = "knowledge_base"` and `retry_count = 1`. FastAPI returns the answer. |

If step 5 fails, the graph still tries the rewritten query on the web. Only another insufficient web result leads to the fixed fallback.

## State contract

[GraphState](state.py) is a `TypedDict` with `total=False`. Nodes return partial updates. The API initializes the first three fields below, and later nodes populate the rest.

| Field | Type | Meaning |
| --- | --- | --- |
| `question` | `str` | Original input used for routing, grading and answering. |
| `search_query` | `str` | Current retrieval text. Only the rewrite node changes it. |
| `retry_count` | `int` | Number of query rewrites, initially 0. |
| `route` | `str` | Initial choice of `direct_answer` or `knowledge_base`. |
| `documents` | `list[Document]` | Latest retrieved passages and metadata. |
| `relevant` | `bool` | Whether the latest batch provides enough evidence. |
| `source` | `str` | Current retrieval source or terminal label, one of `knowledge_base`, `web`, `direct`, `none`. |
| `answer` | `str` | Final generated text, conversational reply or fixed fallback. |

### Reading the output

Only `answer` reaches the browser. The graph keeps `source` and `retry_count` in its result. A question can start on the `knowledge_base` route and finish with `source = "web"`. The source describes the final outcome, so it cannot tell you every source the graph tried.

For grounded answers, the generator receives numbered passages with source URLs and is prompted to cite them as `[1]`, `[2]` and so on. The numbering starts at 1 within the final batch. The API does not return a separate URL list or validate citations. To inspect the mapping in Python after `graph.invoke`, use the returned state.

```python
if result["source"] in {"knowledge_base", "web"}:
    for number, doc in enumerate(result["documents"], start=1):
        print(f"[{number}] {doc.metadata.get('source', 'Unknown')}")
```

## Verification

In `agentic-rag/frontend`, run `npm run lint` and `npm run build`. In the browser, submit a suggested question, copy the answer, then reopen it from **History**. Check the layout at both desktop and mobile widths.

Use controlled router and grader outputs to check the graph independently of changing model responses and web results. Each row starts with a fresh state. Grader decisions appear in execution order.

| Test case | Grader decisions | Terminal node | Final source | Rewrites |
| --- | --- | --- | --- | --- |
| Greeting | No grading | `direct_answer` | `direct` | 0 |
| Indexed answer | Pass | `generate` | `knowledge_base` | 0 |
| Web answer | Fail, pass | `generate` | `web` | 0 |
| Rewritten index query succeeds | Fail, fail, pass | `generate` | `knowledge_base` | 1 |
| Rewritten web query succeeds | Fail, fail, fail, pass | `generate` | `web` | 1 |
| Evidence exhausted | Four failures | `fallback` | `none` | 1 |

## Current limitations and next steps

| Current behavior | Suggested improvement |
| --- | --- |
| A provider exception can interrupt the run. The fallback handles insufficient evidence only. | Handle provider errors explicitly and distinguish service failures from missing information. |
| Reindexing overwrites matching positional IDs and can leave stale records if the corpus shrinks. | Track document versions and remove obsolete chunks during refresh. |
| The grader makes one decision for a whole batch. A passing batch may still contain irrelevant passages. | Evaluate passage selection and citation accuracy on a small set of known questions. |
| Browser history lets users revisit answers, but the graph starts fresh on each request. | Add thread IDs and a LangGraph checkpointer for conversational memory. |
| The API returns only the answer. | Expose source links and add LangSmith tracing to inspect retrieval decisions and latency. |
| Local development uses separate Python and Node.js processes. | Package the services with Docker and document a cloud deployment. |
