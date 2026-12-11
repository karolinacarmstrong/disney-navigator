import heapq
import math

from data_loader import area_connections
from area_registry import normalize_area


def canonical_area(park, area):
    """
    Converts known area names to canonical IDs.

    Unknown names are preserved to maintain
    compatibility with existing graph tests.
    """
    canonical = normalize_area(park, area)

    if canonical is not None:
        return canonical

    return area


def build_graph(park):
    """
    Builds a directed walking graph using canonical area IDs.

    Connections are not automatically reversed.
    """

    graph = {}

    park_connections = area_connections[
        area_connections["park"] == park
    ]

    for _, row in park_connections.iterrows():

        start = canonical_area(
            park,
            row["from_area"]
        )

        end = canonical_area(
            park,
            row["to_area"]
        )

        try:
            minutes = float(row["walking_minutes"])
        except (ValueError, TypeError):
            continue

        if not math.isfinite(minutes) or minutes < 0:
            continue

        graph.setdefault(start, {})
        graph.setdefault(end, {})

        graph[start][end] = min(
            minutes,
            graph[start].get(end, float("inf"))
        )

    return graph


def get_walking_time(park, current_area, target_area):
    """
    Calculates the shortest walking time using Dijkstra.

    Returns None when no route is available.
    """

    start = canonical_area(park, current_area)

    destination = canonical_area(park, target_area)

    if start == destination:
        return 0

    graph = build_graph(park)

    if start not in graph or destination not in graph:
        return None

    distances = {start: 0}

    queue = [(0, start)]

    while queue:

        current_distance, current_node = heapq.heappop(queue)

        if current_distance > distances.get(
            current_node,
            float("inf")
        ):
            continue

        if current_node == destination:
            return math.ceil(current_distance)

        for neighbor, walking_minutes in graph[current_node].items():

            new_distance = current_distance + walking_minutes

            if new_distance < distances.get(
                neighbor,
                float("inf")
            ):

                distances[neighbor] = new_distance

                heapq.heappush(
                    queue,
                    (new_distance, neighbor)
                )

    return None