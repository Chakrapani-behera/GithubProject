import tree_sitter_python

from tree_sitter import Parser, Language

PY_LANGUAGE = Language(tree_sitter_python.language())

parser = Parser(PY_LANGUAGE)


def parse_python_file(file_path: str):
    with open(file_path, "rb") as file:
        source_code = file.read()

    tree = parser.parse(source_code)

    return tree



