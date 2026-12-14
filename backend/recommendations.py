from recommendation import recommend_top as recommend_top_engine


def recommend_top(
    park,
    area,
    completed,
    current_time,
    limit=4,
    max_walking=None,
    origin=None
):
    if max_walking is None and origin is None and limit == 4:
        return recommend_top_engine(
            park,
            area,
            completed,
            current_time
        )

    return recommend_top_engine(
        park,
        area,
        completed,
        current_time,
        limit=limit,
        max_walking=max_walking,
        origin=origin
    )