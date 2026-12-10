
import heapq
import math

from data_loader import area_connections


def get_walking_time(
    park,
    current_area,
    target_area
):
    """
    Calculates the shortest walking time between
    two areas using Dijkstra's algorithm.

    Connections are treated as directed.
    Returns None if no route is available.
    """

    if current_area == target_area:
        return 0

    park = str(park).strip()
    current_area = str(current_area).strip()
    target_area = str(target_area).strip()

    connections = area_connections[
        area_connections["park"].astype(str).str.strip() == park
    ]

    graph = {}

    for _, row in connections.iterrows():

        origin = str(row["from_area"]).strip()
        destination = str(row["to_area"]).strip()

        try:
            minutes = float(row["walking_minutes"])
        except (TypeError, ValueError):
            continue

        if minutes < 0:
            continue

        graph.setdefault(origin, []).append(
            (destination, minutes)
        )

    distances = {
        current_area: 0
    }

    priority_queue = [
        (0, current_area)
    ]

    while priority_queue:

        current_distance, current_node = heapq.heappop(
            priority_queue
        )

        if current_distance > distances.get(
            current_node,
            float("inf")
        ):
            continue

        if current_node == target_area:
            return math.ceil(current_distance)

        for neighbor, weight in graph.get(
            current_node,
            []
        ):

            new_distance = current_distance + weight

            if new_distance < distances.get(
                neighbor,
                float("inf")
            ):

                distances[neighbor] = new_distance

                heapq.heappush(
                    priority_queue,
                    (new_distance, neighbor)
                )

    return None
