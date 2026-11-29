def analyze_file(tree):

    result = {
        "imports": [],
        "classes": [],
        "functions": []
    }

    root = tree.root_node

    def get_function_name(node):
        for child in node.children:
            if child.type == "identifier":
                return child.text.decode("utf-8")
        return None

    def get_parameters(node):
        parameters = []
        for child in node.children:
            if child.type == "parameters":
                for parameter in child.children:
                    if parameter.type == "identifier":
                        parameters.append(
                            parameter.text.decode("utf-8")
                        )
        return parameters

    def get_calls(node):
        """Iterative BFS to collect all function call names within a node."""
        calls = []
        cursor = node.walk()

        visited_children = False
        while True:
            if not visited_children:
                current = cursor.node
                if current.type == "call":
                    for child in current.children:
                        if child.type == "identifier":
                            calls.append(child.text.decode("utf-8"))
                            break

            if not visited_children and cursor.goto_first_child():
                visited_children = False
            elif cursor.goto_next_sibling():
                visited_children = False
            elif cursor.goto_parent():
                visited_children = True
                if cursor.node == node:
                    break
            else:
                break

        return calls

    # Use tree-sitter's cursor for safe traversal of the full AST
    # without Python-level recursion.
    # Stack items: (node, current_class)
    cursor = root.walk()
    stack = [(root, None)]

    # Iterative DFS using an explicit stack
    # We do NOT use cursor.walk() for the outer loop because we need
    # to selectively skip subtrees (e.g. function bodies).
    # Instead we manually push children onto the stack.
    node_stack = [(root, None)]

    while node_stack:
        node, current_class = node_stack.pop()

        # -------------------------
        # IMPORT
        # -------------------------
        if node.type in ("import_statement", "import_from_statement"):
            result["imports"].append(node.text.decode("utf-8"))
            # No children to push

        # -------------------------
        # CLASS
        # -------------------------
        elif node.type == "class_definition":
            class_name = get_function_name(node)
            class_data = {
                "name": class_name,
                "start_line": node.start_point[0] + 1,
                "end_line": node.end_point[0] + 1,
                "methods": []
            }
            result["classes"].append(class_data)
            # Push children with this class as context
            for child in node.children:
                node_stack.append((child, class_name))

        # -------------------------
        # FUNCTION
        # -------------------------
        elif node.type == "function_definition":
            function_name = get_function_name(node)
            parameters = get_parameters(node)
            calls = get_calls(node)

            function_data = {
                "name": function_name,
                "parameters": parameters,
                "start_line": node.start_point[0] + 1,
                "end_line": node.end_point[0] + 1,
                "calls": calls
            }

            if current_class is None:
                result["functions"].append(function_data)
            else:
                for class_data in result["classes"]:
                    if class_data["name"] == current_class:
                        class_data["methods"].append(function_data)
                        break

            # Don't push children — avoids descending into nested defs

        # -------------------------
        # RECURSE for all other nodes
        # -------------------------
        else:
            for child in node.children:
                node_stack.append((child, current_class))

    return result