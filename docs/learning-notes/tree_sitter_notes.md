# Tree-Sitter & Python Quick Revision

## 1. Safety Setup (`exist_ok=True`)
```python
import os
os.makedirs("workspace", exist_ok=True)
```
* **Why:** Creates folders and ignores errors if they already exist (**Idempotent**).
* **Catch:** Crashes if a regular *file* already uses that exact name.

---

## 2. Parser Setup (`tree-sitter>=0.22.0`)
```python
from tree_sitter import Language, Parser
import tree_sitter_python

# 1. Load the grammar rules
PY_LANGUAGE = Language(tree_sitter_python.language())

# 2. Bind language rules directly to the parser worker
parser = Parser(PY_LANGUAGE)
```

---

## 3. Reading Files Safe for Parsing
```python
with open("script.py", "rb") as file:
    source_code = file.read()

tree = parser.parse(source_code)
print(tree.root_node) # Prints structural text representation automatically
```
* **Why `"rb"` (Binary Mode)?** 
  * Prevents Python from messing with file lengths or changing `\r\n` to `\n`.
  * Tree-sitter relies on exact mathematical **byte offsets**.

---

## 4. Querying the Tree (Find Specific Code)
Use S-expression patterns inside a `Query` to extract exact components like function names.

```python
from tree_sitter import Query

# 1. Write the pattern (looks for def name:)
query_string = "(function_definition name: (identifier) @func_name)"
query = Query(PY_LANGUAGE, query_string)

# 2. Run the query on your root node
captures = query.captures(tree.root_node)

# 3. Extract the names from source_code bytes
for node, capture_name in captures:
    func_bytes = source_code[node.start_byte : node.end_byte]
    print(f"Found function: {func_bytes.decode('utf-8')}")
```

---

## 5. Crucial Rules to Remember

### Variable Scoping
* Python uses **Function Scoping**, not Block Scoping.
* `source_code` is created *inside* the `with` block but is fully usable *outside* it.
* The `file` variable remains accessible outside, but its connection to disk is killed (`file.closed == True`).
