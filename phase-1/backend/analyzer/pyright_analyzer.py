
import os
import json
import subprocess
import itertools

from pathlib import Path
from code_graph import build_code_graph
from graph_operations import (
    get_all_functions,
    get_callees,
    get_callers,
    get_all_dependencies
)
# ============================================================
# 1. REPOSITORY CONFIGURATION
# ============================================================

repository_path = Path(
    "/home/chintu/Documents/GithubProject/phase-1/backend/workspace/test"
).resolve()

if not repository_path.exists():
    raise FileNotFoundError(
        f"Repository not found: {repository_path}"
    )


# ============================================================
# 2. START PYRIGHT LANGUAGE SERVER
# ============================================================

process = subprocess.Popen(
    ["pyright-langserver", "--stdio"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=False,
    bufsize=0
)


# ============================================================
# 3. READ LSP MESSAGES
# ============================================================

def read_exactly(length):

    data = b""

    while len(data) < length:

        chunk = process.stdout.read(length - len(data))

        if not chunk:
            raise RuntimeError(
                "Pyright connection closed unexpectedly"
            )

        data += chunk

    return data


def read_message():

    headers = {}

    while True:

        line = process.stdout.readline()

        if not line:

            exit_code = process.poll()

            print("Pyright exit code:", exit_code)

            if exit_code is not None:
                stderr_output = process.stderr.read().decode(
                    "utf-8",
                    errors="replace"
                )
                print("Pyright stderr:", stderr_output)

            raise RuntimeError("Pyright connection closed")

        line = line.decode("utf-8").strip()

        if not line:
            break

        key, value = line.split(":", 1)

        headers[key.lower()] = value.strip()

    content_length = int(headers["content-length"])

    body = read_exactly(content_length)

    return json.loads(body.decode("utf-8"))

# ============================================================
# 4. SEND LSP MESSAGES
# ============================================================

def send_message(message):

    content = json.dumps(message).encode("utf-8")

    request = (
        f"Content-Length: {len(content)}\r\n\r\n"
    ).encode("utf-8") + content

    process.stdin.write(request)

    process.stdin.flush()


# ============================================================
# 5. READ RESPONSE FOR A PARTICULAR REQUEST
# ============================================================

def read_response(request_id):

    while True:

        message = read_message()

        # Ignore server notifications.
        if message.get("id") != request_id:
            continue

        if "error" in message:
            raise RuntimeError(
                f"LSP error: {message['error']}"
            )

        return message


# ============================================================
# 6. INITIALIZE PYRIGHT
# ============================================================

root_uri = repository_path.as_uri()

send_message({
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "processId": os.getpid(),
        "rootUri": root_uri,
        "capabilities": {
            "textDocument": {
                "documentSymbol": {
                    "hierarchicalDocumentSymbolSupport": True
                }
            }
        },
        "workspaceFolders": [
            {
                "uri": root_uri,
                "name": repository_path.name
            }
        ]
    }
})

initialize_response = read_response(1)

print("Pyright initialized successfully.")

# Notify the server that initialization is complete.
send_message({
    "jsonrpc": "2.0",
    "method": "initialized",
    "params": {}
})


# ============================================================
# 7. REQUEST ID GENERATOR
# ============================================================

request_ids = itertools.count(2)


def send_request(method, params):

    request_id = next(request_ids)

    send_message({
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
        "params": params
    })

    return read_response(request_id)


# ============================================================
# 8. FIND ALL PYTHON FILES
# ============================================================

def get_python_files(repository_path):

    ignored_dirs = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        "dist",
        "build"
    }

    python_files = []

    for file in repository_path.rglob("*.py"):

        if any(
            part in ignored_dirs
            for part in file.parts
        ):
            continue

        python_files.append(file.resolve())

    return python_files


files = get_python_files(repository_path)

print("\nPython files found:", len(files))

for file in files:
    print(file)


# ============================================================
# 9. OPEN FILES IN PYRIGHT
# ============================================================

def open_file(file_path):

    file_path = Path(file_path).resolve()

    file_uri = file_path.as_uri()

    with open(
        file_path,
        "r",
        encoding="utf-8"
    ) as file:

        source_code = file.read()

    send_message({
        "jsonrpc": "2.0",
        "method": "textDocument/didOpen",
        "params": {
            "textDocument": {
                "uri": file_uri,
                "languageId": "python",
                "version": 1,
                "text": source_code
            }
        }
    })

    return file_uri


opened_files = []

for file in files:

    file_uri = open_file(file)

    opened_files.append({
        "file_path": str(file),
        "file_uri": file_uri
    })

print("\nOpened files:", len(opened_files))


# ============================================================
# 10. EXTRACT DOCUMENT SYMBOLS
# ============================================================

def collect_symbols(
    symbols,
    file_path,
    all_symbols
):

    for symbol in symbols:

        all_symbols.append({
            "name": symbol["name"],
            "file_path": file_path,
            "kind": symbol["kind"],
            "range": symbol["range"],
            "selectionRange": symbol["selectionRange"]
        })

        # Recursively collect methods and nested symbols.
        children = symbol.get("children", [])

        if children:

            collect_symbols(
                children,
                file_path,
                all_symbols
            )


all_symbols = []

for file in opened_files:

    response = send_request(
        "textDocument/documentSymbol",
        {
            "textDocument": {
                "uri": file["file_uri"]
            }
        }
    )

    symbols = response.get("result") or []

    collect_symbols(
        symbols,
        file["file_path"],
        all_symbols
    )


print("\nTotal symbols:", len(all_symbols))


# ============================================================
# 11. FILTER CALLABLE SYMBOLS
# ============================================================

# LSP SymbolKind:
# 6  = Method
# 9  = Constructor
# 12 = Function

CALLABLE_KINDS = {
    6,
    9,
    12
}

callable_symbols = [
    symbol
    for symbol in all_symbols
    if symbol["kind"] in CALLABLE_KINDS
]

print(
    "Total callable symbols:",
    len(callable_symbols)
)


# ============================================================
# 12. PREPARE CALL HIERARCHY
# ============================================================

def prepare_call_hierarchy(
    file_uri,
    line,
    character
):

    response = send_request(
        "textDocument/prepareCallHierarchy",
        {
            "textDocument": {
                "uri": file_uri
            },
            "position": {
                "line": line,
                "character": character
            }
        }
    )

    return response.get("result") or []


# ============================================================
# 13. GET OUTGOING CALLS
# ============================================================

def get_outgoing_calls(item):

    response = send_request(
        "callHierarchy/outgoingCalls",
        {
            "item": item
        }
    )

    return response.get("result") or []


# ============================================================
# 14. EXTRACT FUNCTION RELATIONSHIPS
# ============================================================

def extract_relationships(callable_symbols):

    relationships = []

    seen_edges = set()

    for symbol in callable_symbols:

        file_uri = Path(
            symbol["file_path"]
        ).resolve().as_uri()

        position = symbol["selectionRange"]["start"]

        # Find the function in Pyright's call hierarchy.
        items = prepare_call_hierarchy(
            file_uri,
            position["line"],
            position["character"]
        )

        if not items:
            continue

        item = items[0]

        # Find functions called by this function.
        outgoing_calls = get_outgoing_calls(item)

        for call in outgoing_calls:

            caller = item

            callee = call["to"]

            edge = (
                caller["uri"],
                caller["selectionRange"]["start"]["line"],
                caller["selectionRange"]["start"]["character"],

                callee["uri"],
                callee["selectionRange"]["start"]["line"],
                callee["selectionRange"]["start"]["character"]
            )

            if edge in seen_edges:
                continue

            seen_edges.add(edge)

            relationships.append({

                "caller": caller["name"],

                "caller_file": caller["uri"],

                "caller_line": (
                    caller["selectionRange"]["start"]["line"]
                ),

                "callee": callee["name"],

                "callee_file": callee["uri"],

                "callee_line": (
                    callee["selectionRange"]["start"]["line"]
                ),

                "relationship": "CALLS"
            })

    return relationships


# ============================================================
# 15. RUN RELATIONSHIP EXTRACTION
# ============================================================

relationships = extract_relationships(
    callable_symbols
)

print("\n========== RELATIONSHIPS ==========")

for relationship in relationships:

    print(relationship)


print(
    "\nTotal relationships:",
    len(relationships)
)

G = build_code_graph(relationships)

print("Total nodes:", G.number_of_nodes())
print("Total edges:", G.number_of_edges())
for source, target, data in G.edges(data=True):
    print(
        G.nodes[source]["name"],
        "-->",
        G.nodes[target]["name"]
    )
for node, data in G.nodes(data=True):

    if data["name"] == "login":
        login_id = node

print("\nFunctions called by login:")

print(get_callees(G, login_id))

# ============================================================
# 16. SHUT DOWN PYRIGHT
# ============================================================

try:

    shutdown_response = send_request(
        "shutdown",
        {}
    )

    send_message({
        "jsonrpc": "2.0",
        "method": "exit",
        "params": {}
    })

    process.wait(timeout=5)

except Exception:

    process.terminate()

    process.wait()

print("\nPyright stopped.")
