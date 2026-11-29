import sys
import os

# Ensure the backend/ directory is on sys.path so `parser` package can be found
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathlib import Path
from parser.python_parser import parse_python_file
from parser.structure_extractor import analyze_file

IGNORED_DIRECTORIES = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
}


def scan_repository(repository_path: str):

    repository = Path(repository_path)

    results = []

    for file_path in repository.rglob("*"):

        if not file_path.is_file():
            continue

        if any(
            directory in IGNORED_DIRECTORIES
            for directory in file_path.parts
        ):
            continue

        if file_path.suffix == ".py":

            print("Processing:", file_path)

            # 1. Parse
            tree = parse_python_file(
                str(file_path)
            )

            # 2. Extract structure
            structure = analyze_file(tree)

            results.append({
                "file_path": str(file_path),
                "structure": structure
            })

    return results
print(scan_repository("/home/chintu/Documents/GithubProject/phase-1/backend/parser"))

# Example of how to run it:
if __name__ == "__main__":
    import json

    # Path to the parser directory, relative to this script
    repo_path = os.path.join(os.path.dirname(__file__), "..", "parser")

    print(f"Scanning: {os.path.abspath(repo_path)}\n")
    results = scan_repository(repo_path)

    print(f"\nFound {len(results)} Python file(s):\n")
    for item in results:
        print(f"  {item['file_path']}")

    print("\n--- Full Output ---")
    print(json.dumps(results, indent=2))