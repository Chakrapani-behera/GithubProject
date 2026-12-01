import networkx as nx


def get_all_functions(G):

    functions = []

    for node, data in G.nodes(data=True):

        functions.append({
            "id": node,
            "name": data["name"],
            "file": data["file"],
            "line": data["line"]
        })

    return functions


def get_callees(G, function_id):

    callees = []

    for node in G.successors(function_id):

        callees.append({
            "name": G.nodes[node]["name"],
            "file": G.nodes[node]["file"],
            "line": G.nodes[node]["line"]
        })

    return callees


def get_callers(G, function_id):

    callers = []

    for node in G.predecessors(function_id):

        callers.append({
            "name": G.nodes[node]["name"],
            "file": G.nodes[node]["file"],
            "line": G.nodes[node]["line"]
        })

    return callers


def get_all_dependencies(G, function_id):

    dependencies = []

    for node in nx.descendants(G, function_id):

        dependencies.append({
            "name": G.nodes[node]["name"],
            "file": G.nodes[node]["file"],
            "line": G.nodes[node]["line"]
        })

    return dependencies