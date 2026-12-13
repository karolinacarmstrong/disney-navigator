"""Shortest paths on candidate pedestrian edges, not turn-by-turn guidance."""
import heapq


def shortest_path(graph, start, end):
    edges = graph['edges']
    if start not in edges or end not in edges:
        return None
    distances = {start: 0.0}
    previous = {}
    queue = [(0.0, start)]
    while queue:
        distance, node = heapq.heappop(queue)
        if distance != distances[node]:
            continue
        if node == end:
            path = [end]
            while path[-1] != start:
                path.append(previous[path[-1]])
            return {'distance_m': distance, 'nodes': path[::-1], 'quality': 'osm_candidate'}
        for neighbor, weight in edges[node].items():
            candidate = distance + weight
            if candidate < distances.get(neighbor, float('inf')):
                distances[neighbor] = candidate
                previous[neighbor] = node
                heapq.heappush(queue, (candidate, neighbor))
    return None
