from area_graph import build_graph
from area_registry import load_registry

PARKS = ["AK", "EPCOT", "HS", "MK"]


def reachable(graph, start):
    visited = set()
    stack = [start]

    while stack:
        node = stack.pop()

        if node in visited:
            continue

        visited.add(node)
        stack.extend(
            neighbor
            for neighbor in graph.get(node, {})
            if neighbor not in visited
        )

    return visited


registry = load_registry()

for park in PARKS:
    print(f"\n========== {park} ==========")

    graph = build_graph(park)

    registered = set(
        registry.loc[
            registry["park"] == park,
            "area_id"
        ]
    )

    graph_nodes = set(graph)

    missing = registered - graph_nodes

    print(f"Areas registered: {len(registered)}")
    print(f"Areas in graph: {len(graph_nodes)}")

    print("\nAREAS MISSING FROM GRAPH:")
    for area in sorted(missing):
        print(f"  - {area}")

    print("\nCONNECTIONS:")
    for start, neighbors in sorted(graph.items()):
        for end, minutes in sorted(neighbors.items()):
            reverse = end in graph.get(start, {}) and (
                start in graph.get(end, {})
            )

            status = "BIDIRECTIONAL" if reverse else "ONE-WAY"

            print(
                f"  {start} -> {end}: "
                f"{minutes} min [{status}]"
            )

    print("\nUNREACHABLE AREAS:")

    for start in sorted(graph_nodes):
        accessible = reachable(graph, start)
        unreachable = graph_nodes - accessible

        if unreachable:
            print(
                f"  From {start}: "
                f"{', '.join(sorted(unreachable))}"
            )