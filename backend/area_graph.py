import heapq
import math

from data_loader import area_connections
from area_registry import normalize_area, get_routable_areas


def canonical_area(park, area):
    """Resolve registered area names; unknown names return None."""
    return normalize_area(park, area)


def build_graph(park):
    """
    Builds a directed walking graph using canonical area IDs.

    Connections are not automatically reversed.
    """

    graph = {}
    routable = get_routable_areas(park)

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

        if start not in routable or end not in routable or start == end:
            continue

        try:
            minutes = float(row["walking_minutes"])
        except (ValueError, TypeError):
            continue

        if not math.isfinite(minutes) or minutes <= 0:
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

    routable = get_routable_areas(park)
    if start not in routable or destination not in routable:
        return None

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