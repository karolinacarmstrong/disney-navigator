from fastapi import FastAPI

from data_loader import attractions

from models import RecommendationRequest

from recommendation import recommend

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