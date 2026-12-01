import networkx as nx


def build_code_graph(relationships):

    G = nx.DiGraph()

    for relationship in relationships:

        caller_id = (
            relationship["caller_file"],
            relationship["caller_line"]
        )

        callee_id = (
            relationship["callee_file"],
            relationship["callee_line"]
        )

        G.add_node(
            caller_id,
            name=relationship["caller"],
            file=relationship["caller_file"],
            line=relationship["caller_line"]
        )

        G.add_node(
            callee_id,
            name=relationship["callee"],
            file=relationship["callee_file"],
            line=relationship["callee_line"]
        )

        G.add_edge(
            caller_id,
            callee_id,
            relationship=relationship["relationship"]
        )

    return G