from fastapi import FastAPI

from data_loader import attractions

from models import RecommendationRequest

from recommendation import recommend

from recommendations import recommend_top

from queue_service import get_wait_times

from queue_service import (
    get_live_waits
)

app = FastAPI()


@app.get("/")
def health():

    return {
        "status": "running"
    }


@app.get("/attractions")
def get_attractions():

    return attractions.to_dict(
        orient="records"
    )


@app.post("/recommend")
def next_activity(
        request: RecommendationRequest
):

    recommendation = recommend(
    request.park,
    request.area,
    request.completed,
    request.current_time
)

    return recommendation


@app.post(
    "/recommendations"
)
def top_recommendations(
        request:
        RecommendationRequest
):

    return recommend_top(
        request.park,
        request.area,
        request.completed,
        request.current_time
    )

@app.get("/waits")
def waits():

    return get_wait_times()


@app.get("/waits/{park}")
def waits(
        park: str
):

    return get_live_waits(
        park
    )