# NotebookLM Mini - Source Collection Agent

A small clone of the *information collection* stage of
[NotebookLM](https://notebooklm.google.com/): the user provides a topic, and a
LangChain agent runs web searches through **Tavily**, gathers candidate sources,
**pauses and asks the user to approve which sources to keep** (Human-in-the-Loop),
and finally writes an initial summary grounded only in the approved sources.

## What this project demonstrates

- Building an agent with LangChain's `create_agent`
- Connecting the Tavily search engine as a tool (`TavilySearch`)
- Human-in-the-Loop with `HumanInTheLoopMiddleware`
- Memory / resume-after-interrupt with a Checkpointer (`InMemorySaver`)
- A Streamlit UI for reviewing and selecting the sources

## Flow

```
User topic
   |
   v
tavily_search    - the agent runs several search queries
   |
   v
submit_sources   - HITL pause: the user chooses which sources to keep
   |             (approve / edit / reject)
   v
Initial summary  - grounded only in the approved sources
```

The agent pauses only on the `submit_sources` tool. Tavily searches run
automatically; only the final list of sources is sent to the user for approval.

## Installation

Requires **Python 3.10+**. `TAVILY_API_KEY` is always required (search -
[app.tavily.com](https://app.tavily.com/), free tier available). For the LLM you
have three options: **Gemini** (free, recommended), a **local model** via Ollama
(free), or **Claude** (paid). See below.

```bash
# 1. Virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure keys / settings
cp .env.example .env      # then edit .env
```

### Free run (recommended: Google Gemini)

The best option that is both free and high quality (including Hebrew) is a Gemini
key from the free tier (no credit card). `TAVILY_API_KEY` is also needed (free).
Tested end-to-end:

```bash
# 1. Free key at https://aistudio.google.com/apikey  ->  Create API key
# 2. In .env:
#      TAVILY_API_KEY=...
#      GOOGLE_API_KEY=...
#      MODEL=google_genai:gemini-2.5-flash
```

### Alternative free run (local model, no LLM key at all)

Run the LLM locally with [Ollama](https://ollama.com/) - no cloud. Only
`TAVILY_API_KEY` is required:

```bash
# Windows: winget install Ollama.Ollama
ollama pull qwen2.5:14b
pip install langchain-ollama
# In .env:  MODEL=ollama:qwen2.5:14b
```

> Note: small local models (7B-8B) are unreliable at the multi-step tool
> sequence (search -> submit_sources) and produce lower-quality text. Use
> `qwen2.5:14b` or larger - or simply the free Gemini option for better quality.

## Running

**Graphical UI (Streamlit):**

```bash
streamlit run app.py
```

Enter a topic in the chat box -> the agent searches -> a list of sources with
checkboxes is shown -> select which to keep and click "Approve selected sources"
-> an initial summary is produced.

**Terminal (no UI):**

```bash
python cli.py
```

## Example topics

- `Generative AI in education`
- `The James Webb Space Telescope latest discoveries`
- `Pros and cons of solar energy`
- `LangChain agents vs. LangGraph`
- `History of the Python programming language`

## Project structure

| File | Description |
|------|-------------|
| `agent.py` | Core of the project - builds the agent, the `submit_sources` tool, HITL, checkpointer, and helper functions |
| `app.py` | Streamlit UI (Stage C) |
| `cli.py` | Terminal runner |
| `requirements.txt` | Dependencies |
| `.env.example` | Template for API keys / settings |

## Configuration (optional)

Set in `.env`:

- `MODEL` - selects the model. The code default is `anthropic:claude-sonnet-4-6`,
  but it is recommended to set one of these explicitly:
  - `google_genai:gemini-2.5-flash` - free, good quality (recommended)
  - `ollama:qwen2.5:14b` - free, local, no LLM key
  - `anthropic:claude-opus-4-8` / `anthropic:claude-sonnet-4-6` - paid, highest quality
- `TAVILY_MAX_RESULTS` - number of results per search (default `5`).

## How the HITL works (technical)

`HumanInTheLoopMiddleware` is configured with `interrupt_on={"submit_sources": ...}`.
When the agent calls `submit_sources`, the graph pauses (`interrupt`) and returns
the list of sources under `result["__interrupt__"]`. The UI displays them, and the
user's selection is translated into a decision:

- **all selected** -> `approve`
- **subset selected** -> `edit` (the tool receives only the selected sources)
- **none selected** -> `reject`

Execution resumes with `Command(resume={"decisions": [...]})`, and the
`InMemorySaver` checkpointer persists the conversation state to enable the resume.



## Author

**Rivky Peretz**
[GitHub](https://github.com/rivky9523) · [Email](mailto:r0548551732@gmail.com)