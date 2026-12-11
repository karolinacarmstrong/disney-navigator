import heapq
import math

from data_loader import area_connections
from area_normalization import normalize_area


def build_graph(park):
    """
    Builds the walking network for one Disney park.
    Connections are directed unless both directions
    are explicitly present in the CSV.
    """

    graph = {}

    park_connections = area_connections[
        area_connections["park"] == park
    ]

    for _, row in park_connections.iterrows():

        start = normalize_area(
            park,
            row["from_area"]
        )

        end = normalize_area(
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
    Returns the shortest walking time using Dijkstra.

    Returns None when no route exists.
    """

    start = normalize_area(park, current_area)
    destination = normalize_area(park, target_area)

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
            current_node, float("inf")
        ):
            continue

        if current_node == destination:
            return math.ceil(current_distance)

        for neighbor, walking_minutes in graph[current_node].items():

            new_distance = current_distance + walking_minutes

            if new_distance < distances.get(
                neighbor, float("inf")
            ):

                distances[neighbor] = new_distance

                heapq.heappush(
                    queue,
                    (new_distance, neighbor)
                )

    return None