from recommendation import recommend_top as recommend_top_engine


def recommend_top(
    park,
    area,
    completed,
    current_time,
    limit=4,
    max_walking=None
):
    if max_walking is None:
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
        max_walking=max_walking
    )