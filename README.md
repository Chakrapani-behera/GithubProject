# CodeScope AI

> **An AI-powered code analysis platform that understands your GitHub repositories at a structural level — not just as text, but as a living graph of functions, classes, and their relationships.**

---

## The Problem

Modern codebases are large. Even experienced developers spend hours navigating unfamiliar repositories, tracing how a function is called, understanding which classes depend on what, or figuring out the full call chain before making a change.

Existing tools either:
- **Grep and search** — find text, not meaning
- **Static linters** — flag syntax issues, not architecture
- **AI assistants** — reason about code snippets, not whole repos

**CodeScope AI** bridges that gap. It clones your repository, parses every file into a structured AST, uses a real Language Server (Pyright) to resolve cross-file call hierarchies, and builds a machine-readable graph of your codebase — ready to power AI features like "explain this module", "trace all callers of X", or "summarize what changed".

---

## Why I Built This

I wanted to understand how tools like GitHub Copilot's workspace context, Sourcegraph Cody, or Cursor's codebase indexing actually work at an engineering level.

So I built one from scratch:
- No LangChain wrappers
- No magic SDKs
- Raw Language Server Protocol (LSP) over stdin/stdout
- Real AST traversal with tree-sitter

This project is a learning-driven engineering deep dive into the infrastructure that makes AI coding tools actually *understand* code.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 15 (App Router), TypeScript |
| **Backend** | FastAPI (Python), Uvicorn |
| **Auth** | GitHub OAuth 2.0 (cookie-based token) |
| **AST Parsing** | [tree-sitter](https://tree-sitter.github.io/) + `tree-sitter-python` |
| **Type Analysis** | [Pyright](https://github.com/microsoft/pyright) Language Server (LSP over stdio) |
| **Git integration** | GitPython (`git.Repo.clone_from`) |
| **HTTP Client** | HTTPX (async) |
| **Env Config** | python-dotenv |

---

## How It Works Internally

### High-Level Flow

```
User clicks "Connect GitHub"
        │
        ▼
GitHub OAuth 2.0 → access token stored in HttpOnly cookie
        │
        ▼
Frontend lists the user's repos via /api/github/repositories
        │
        ▼
User clicks "Analyze Repository"
        │
        ▼
Backend clones the repo locally using GitPython
        │
        ▼
Repository Scanner walks every .py file (skips .git, venv, node_modules…)
        │
        ├─► tree-sitter Parser → builds a Concrete Syntax Tree (CST)
        │
        └─► Structure Extractor → walks the CST with iterative DFS
                 │
                 ├── Imports extracted
                 ├── Classes (name, line range, methods)
                 └── Functions (name, params, line range, calls made)
        │
        ▼
Pyright Analyzer → spawns Pyright as a subprocess Language Server
        │
        ├── LSP initialize handshake (JSON-RPC over stdio)
        ├── textDocument/didOpen for every file
        ├── textDocument/documentSymbol → all symbols per file
        ├── textDocument/prepareCallHierarchy → call graph entry point
        └── callHierarchy/outgoingCalls → resolve cross-file call edges
        │
        ▼
Relationships: [ { caller, callee, file, line } ] — a true call graph
```

### Key Components

#### `parser/python_parser.py`
Uses **tree-sitter** to parse Python source into a Concrete Syntax Tree (CST). Tree-sitter is the same parser used by Neovim, GitHub, and Helix — it's incremental, error-tolerant, and extremely fast.

```python
PY_LANGUAGE = Language(tree_sitter_python.language())
parser = Parser(PY_LANGUAGE)
tree = parser.parse(source_bytes)
```

#### `parser/structure_extractor.py`
Walks the CST using an **iterative DFS with an explicit stack** (no Python recursion — avoids stack overflows on large files). Extracts:
- All imports
- Class definitions with their method lists
- Top-level and nested function definitions
- Intra-function call names (via BFS cursor walk)

#### `scanner/repository_scanner.py`
Recursively walks the cloned repo, skipping junk directories (`.git`, `node_modules`, `__pycache__`, etc.), then pipelines each `.py` file through parse → extract.

#### `analyzer/pyright_analyzer.py`
The most technically sophisticated piece. It:
1. **Spawns Pyright** as a child process (`subprocess.Popen`)
2. Implements a **JSON-RPC 2.0 client** manually over stdin/stdout — the same protocol VS Code uses
3. Performs a full **LSP handshake** (`initialize` → `initialized`)
4. Opens every file with `textDocument/didOpen`
5. Fetches symbols with `textDocument/documentSymbol`
6. Builds the **call hierarchy** using `textDocument/prepareCallHierarchy` and `callHierarchy/outgoingCalls`
7. Deduplicates call edges and outputs a clean relationship list
8. Gracefully shuts Pyright down (`shutdown` → `exit`)

This gives you **type-resolved, cross-file call relationships** — something a simple regex or AST walk cannot do.

#### `app/routes/github.py`
FastAPI routes for:
- `/api/github/login` — redirects to GitHub OAuth
- `/api/github/callback` — exchanges the code for a token, sets an HttpOnly cookie
- `/api/github/repositories` — proxies the GitHub API using the stored token
- `/api/github/repositories/clone` — validates input, clones via GitPython

---

## Project Structure

```
GithubProject/
├── phase-1/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── main.py               # FastAPI app, CORS middleware
│   │   │   ├── config.py             # Env var loading
│   │   │   ├── github_service.py     # GitHub API helpers
│   │   │   └── routes/
│   │   │       └── github.py         # OAuth + repo routes
│   │   ├── parser/
│   │   │   ├── python_parser.py      # tree-sitter CST parser
│   │   │   └── structure_extractor.py# Iterative AST walker
│   │   ├── scanner/
│   │   │   └── repository_scanner.py # Repo file walker + pipeline
│   │   ├── analyzer/
│   │   │   └── pyright_analyzer.py   # LSP client for call graphs
│   │   └── requirements.txt
│   └── frontend/
│       ├── app/
│       │   ├── page.tsx              # Landing page + GitHub connect
│       │   └── repositories/
│       │       └── page.tsx          # Repo list + analyze trigger
│       ├── next.config.ts
│       └── package.json
└── docs/
    └── learning-notes/               # Engineering notes kept during development
```

---

## Installation & Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- A [GitHub OAuth App](https://github.com/settings/developers) (or GitHub App)

### 1. Clone the repo

```bash
git clone https://github.com/Chakrapani-behera/GithubProject.git
cd GithubProject
```

### 2. Backend setup

```bash
cd phase-1/backend

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install gitpython tree-sitter tree-sitter-python pyright
```

Create a `.env` file in the **project root** (`GithubProject/.env`):

```env
GITHUB_CLIENT_ID=your_github_oauth_client_id
GITHUB_CLIENT_SECRET=your_github_oauth_client_secret
GITHUB_CALLBACK_URL=http://localhost:8000/api/github/callback
FRONTEND_URL=http://localhost:3000
GITHUB_APP_ID=your_github_app_id        # only if using a GitHub App
```

Start the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend setup

```bash
cd phase-1/frontend

# Install dependencies
npm install

# Create environment file
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local

# Start the dev server
npm run dev
```

### 4. Open the app

Visit [http://localhost:3000](http://localhost:3000), click **Connect GitHub**, authorize the app, and start analyzing repositories.

---

## What Makes This Technically Interesting

### 1. Manual LSP client over stdio
Instead of using a client library, the Pyright analyzer manually implements JSON-RPC 2.0 — the wire protocol of every modern language server. This means writing the `Content-Length` headers, handling partial reads, and sequencing requests exactly as a real editor would. It's the low-level plumbing that VS Code hides from you.

### 2. Iterative AST traversal (no recursion)
The structure extractor uses an **explicit stack-based DFS** rather than recursive calls. This is intentional: Python's default recursion limit would crash on deeply nested real-world files. The iterative approach also gives fine-grained control over *when* to descend into subtrees (e.g., skip function bodies when you only need the top-level signature).

### 3. BFS cursor walk for intra-function call detection
Inside each function body, a separate **BFS walk using tree-sitter's cursor API** collects all call expressions — without recursion and without re-walking the whole tree.

### 4. OAuth with HttpOnly cookies (not localStorage)
The GitHub access token is stored in an HttpOnly, SameSite=Lax cookie — not in localStorage. This means it's invisible to JavaScript and protected from XSS. The backend then acts as a proxy for all GitHub API calls.

### 5. Type-resolved cross-file call graphs
tree-sitter alone can tell you *what* a function calls syntactically. But Pyright's LSP call hierarchy can tell you *where that function is defined across files*, resolving imports and type aliases. Combined, you get a true dependency graph — not a name-matched approximation.

---

## Roadmap

- [ ] Expose the call graph as a REST API endpoint
- [ ] Visualize the call graph (D3.js / React Flow)
- [ ] Support JavaScript/TypeScript analysis (tree-sitter-javascript + tsserver LSP)
- [ ] Store analysis results in a graph database (Neo4j or SQLite with adjacency lists)
- [ ] AI layer: natural language queries over the call graph ("what calls `authenticate`?")
- [ ] Incremental re-analysis on git diff (only re-parse changed files)

---

## Learning Notes

The [`docs/learning-notes/`](./docs/learning-notes/) folder contains engineering notes written during development:

- `tree_sitter_notes.md` — How tree-sitter's CST differs from a traditional AST
- `github_oauth_notes.md` — The full OAuth 2.0 flow with cookie-based token storage
- `python_fstrings_notes.md` — Python f-string edge cases
- `01-redirectResponse.md` — How FastAPI's `RedirectResponse` works with cookies

---

## License

MIT
