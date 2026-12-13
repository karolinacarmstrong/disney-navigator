from pydantic import BaseModel

class RecommendationRequest(BaseModel):
    park: str
    area: str
    current_time: str | None = None
    completed: list[str]