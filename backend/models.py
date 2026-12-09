from pydantic import BaseModel

class RecommendationRequest(BaseModel):
    park: str
    area: str
    current_time: str
    completed: list[str]