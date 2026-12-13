from area_graph import build_graph
from area_registry import load_registry, get_routable_areas

PARKS = ["AK", "EPCOT", "HS", "MK"]

registry = load_registry()

for park in PARKS:

    print(f"\n{'=' * 50}")
    print(f"PARK: {park}")
    print("=" * 50)

    graph = build_graph(park)

    registered = set(
        registry.loc[
            registry["park"] == park,
            "area_id"
        ]
    )

    navigable = get_routable_areas(park)
    nodes = set(graph.keys())

    missing = navigable - nodes

    print(f"Routable areas: {len(navigable)}")
    print(f"Excluded areas: {sorted(registered - navigable)}")
    print("\nMISSING AREAS:")

    for area in sorted(missing):
        print(f"  {area}")

    print("\nONE-WAY CONNECTIONS:")

    for start, neighbors in graph.items():

        for end, minutes in neighbors.items():

            if start not in graph.get(end, {}):

                print(
                    f"  {start} -> {end}: "
                    f"{minutes} minutes"
                )

    print("\nISOLATED AREAS:")

    for area in sorted(nodes):

        outgoing = len(graph.get(area, {}))

        incoming = sum(
            area in neighbors
            for neighbors in graph.values()
        )

        if outgoing == 0 and incoming == 0:
            print(f"  {area}")

    print("\nSUMMARY:")

    print(f"Registered areas: {len(registered)}")
    print(f"Graph areas: {len(nodes)}")
    print(f"Missing areas: {len(missing)}")