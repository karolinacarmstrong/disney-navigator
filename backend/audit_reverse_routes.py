from area_graph import build_graph, get_walking_time

PARKS = ["AK", "EPCOT", "HS", "MK"]

for park in PARKS:

    print(f"\n{'=' * 50}")
    print(f"PARK: {park}")
    print("=" * 50)

    graph = build_graph(park)

    checked = set()

    for start, neighbors in graph.items():

        for end, minutes in neighbors.items():

            pair = tuple(sorted([start, end]))

            if pair in checked:
                continue

            checked.add(pair)

            forward = get_walking_time(
                park, start, end
            )

            backward = get_walking_time(
                park, end, start
            )

            print(f"\n{start} <-> {end}")
            print(f"Forward: {forward}")
            print(f"Backward: {backward}")

            if backward is None:
                print("STATUS: REVERSE ROUTE MISSING")
            else:
                print("STATUS: ROUTES AVAILABLE")