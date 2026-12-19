
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import math
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from data_loader import attractions
from models import RecommendationRequest
from recommendation import recommend, build_recommendations
from recommendations import recommend_top
from queue_service import get_wait_times
from location_service import identify_area
from navigation_service import navigate
from destination_catalog import browse_attractions
from typing import Literal
from area_registry import get_routable_areas
from opportunity_service import find_opportunities
from notification_engine import notification_engine
from queue_drop_service import find_queue_drops
from queue_monitor import queue_monitor
from visit_state import (
    save_visit,
    save_visit_location,
    get_visit,
    mark_completed,
    unmark_completed,
    reset_completed,
    get_connection,
    utc_now
)
from notification_history import (
    get_notifications,
    mark_notification_read
)
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Disney Navigator API",
    description="Personalized recommendations for Disney parks.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):

    errors = exc.errors()

    for error in errors:

        value = error.get("input")

        if isinstance(value, float) and not math.isfinite(value):
            error["input"] = str(value)

        context = error.get("ctx")

        if context and isinstance(context.get("error"), Exception):
            context["error"] = str(context["error"])

    return JSONResponse(
        status_code=422,
        content={"detail": errors}
    )

class GPSRecommendationRequest(BaseModel):
    park: str

    latitude: float = Field(
        ge=-90,
        le=90
    )

    longitude: float = Field(
        ge=-180,
        le=180
    )

    completed: list[str] = Field(
        default_factory=list
    )

    current_time: str | None = None

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def validate_gps_numbers(cls, value):
        if isinstance(value, bool):
            raise ValueError("GPS coordinates must be numeric values.")

        if isinstance(value, (int, float)) and not math.isfinite(value):
            raise ValueError("GPS coordinates must be finite numbers.")

        return value

class NavigationRequest(BaseModel):
    park: Literal["AK", "EPCOT", "HS", "MK"]
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False, strict=True)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False, strict=True)
    attraction: str = Field(min_length=1, max_length=300)


@app.post("/navigation/route")
def navigation_route(request: NavigationRequest):
    try:
        return navigate(request.park, (request.latitude, request.longitude),
                        request.attraction)
    except (OSError, ValueError, KeyError, TypeError):
        raise HTTPException(status_code=503, detail="Navigation data unavailable")


@app.post('/attractions/gps')
def gps_attractions(request: GPSRecommendationRequest):
    location = get_gps_location(request)
    return {'location': location, 'attractions': browse_attractions(
        request.park, location['area'], (request.latitude, request.longitude))}


@app.post('/attractions/browse')
def manual_attractions(request: RecommendationRequest):
    return {'attractions': browse_attractions(request.park, request.area)}


class OpportunityRequest(BaseModel):
    park: str
    area: str
    completed: list[str] = Field(default_factory=list)
    max_wait: int = Field(default=35, ge=0, le=300)
    max_walking: int = Field(default=15, ge=0, le=120)

def get_request_time(request):
    return (
        request.current_time
        or datetime.now(ZoneInfo("America/New_York")).strftime("%H:%M")
    )



def is_routable_location(location):
    if not isinstance(location, dict):
        return False

    park = location.get("park")
    area_id = location.get("area_id")

    if park not in {"AK", "EPCOT", "HS", "MK"}:
        return False

    if not isinstance(area_id, str):
        return False

    return area_id in get_routable_areas(park)


def get_gps_location(request):

    try:
        location = identify_area(
            park=request.park,
            latitude=request.latitude,
            longitude=request.longitude
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    if location is None:
        raise HTTPException(
            status_code=404,
            detail=(
                "Could not identify a registered park area. "
                "Check the GPS coordinates and park reference data."
            )
        )

    if not is_routable_location(location):
        raise HTTPException(
            status_code=404,
            detail="Location is not in a routable park area."
        )

    return location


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
def next_activity(request: RecommendationRequest):

    return recommend(
        request.park,
        request.area,
        request.completed,
        get_request_time(request)
    )


def ranked_activities(park, area, completed, current_time, origin=None, user_id=None):
    from preferences import read_preferences
    preferences = read_preferences(user_id, park) if user_id else {}
    items = build_recommendations(park, area, completed, current_time,
                                  origin=origin, include_closed=True, preferences=preferences)
    from area_registry import normalize_area
    current = normalize_area(park, area)

    def local(item):
        return current is not None and normalize_area(park, item.get('area')) == current

    def available(item):
        return item.get('availability') not in ('closed', 'unavailable')

    def band(item):
        minutes = item.get('walking_minutes')
        if minutes is None:
            return 5
        return 0 if minutes <= 2 else 1 if minutes <= 5 else 2 if minutes <= 10 else 3 if minutes <= 15 else 4

    def order(item):
        return (band(item), origin is not None and item.get('walking_distance_m') is None,
                -item['score'], item.get('walking_minutes') or 0,
                item.get('name', ''))

    eligible = sorted((i for i in items if available(i) and band(i) <= 3), key=order)
    # Never expand beyond fifteen minutes merely to fill ten slots.
    top = eligible[:10]
    selected = {id(i) for i in top}
    remaining = sorted((i for i in items if id(i) not in selected),
                       key=lambda i: (not available(i), not local(i), *order(i)))
    from walking_service import resolve_destination

    def map_access(item):
        resolved = resolve_destination(park, item['name'], normalize_area(park, item.get('area')))
        if resolved is None:
            return None
        point, quality = resolved
        return {'latitude': point[0], 'longitude': point[1], 'quality': quality}

    return [{**i, 'map_access': map_access(i), 'rank': n, 'primary': id(i) in selected,
             'current_area': local(i), 'walking_band': band(i)}
            for n, i in enumerate(top + remaining, 1)]


@app.post("/recommendations")
def top_recommendations(
    request: RecommendationRequest,
    max_walking: int | None = None,
    ranked: bool = False,
    user_id: str | None = None
):

    if ranked:
        return ranked_activities(request.park, request.area, request.completed, get_request_time(request), user_id=user_id)

    if max_walking is not None:

        if not 0 <= max_walking <= 120:
            raise HTTPException(
                status_code=422,
                detail="max_walking must be between 0 and 120"
            )

        return recommend_top(
            request.park,
            request.area,
            request.completed,
            get_request_time(request),
            max_walking=max_walking
        )

    return recommend_top(
        request.park,
        request.area,
        request.completed,
        get_request_time(request)
    )

@app.get("/waits")
def waits(park: str):
    return get_wait_times(park)


@app.get("/waits/{park}")
def waits_by_park(park: str):
    return get_wait_times(park)


@app.get("/location/gps")
def gps_location(
    park: str,
    latitude: float,
    longitude: float
):

    try:
        location = identify_area(
            park=park,
            latitude=latitude,
            longitude=longitude
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    if location is None:
        raise HTTPException(
            status_code=404,
            detail="No registered park area found near this location."
        )

    return {
        "status": "success",
        "location": location
    }


@app.post("/recommend/gps")
def gps_recommendation(
    request: GPSRecommendationRequest
):

    location = get_gps_location(request)

    result = recommend(
        request.park,
        location["area"],
        request.completed,
        get_request_time(request),
        origin=(request.latitude, request.longitude)
    )

    return {
        "location": location,
        "recommendation": result
    }


@app.post("/recommendations/gps")
def gps_recommendations(
    request: GPSRecommendationRequest,
    max_walking: int | None = None,
    ranked: bool = False,
    user_id: str | None = None
):
    if max_walking is not None and not 0 <= max_walking <= 120:
        raise HTTPException(
            status_code=422,
            detail="max_walking must be between 0 and 120"
        )

    location = get_gps_location(request)

    if ranked:
        return {"location": location, "recommendations": ranked_activities(
            request.park, location["area"], request.completed, get_request_time(request),
            origin=(request.latitude, request.longitude), user_id=user_id)}

    results = recommend_top(
        request.park,
        location["area"],
        request.completed,
        get_request_time(request),
        origin=(request.latitude, request.longitude),
        max_walking=max_walking
    )

    return {
        "location": location,
        "recommendations": results
    }

@app.post("/opportunities")
def get_opportunities(request: OpportunityRequest):

    results = find_opportunities(
        park=request.park,
        area=request.area,
        completed=request.completed,
        max_wait=request.max_wait,
        max_walking=request.max_walking
    )

    return {
        "park": request.park,
        "current_area": request.area,
        "count": len(results),
        "opportunities": results[:4]
    }

class GPSOpportunityRequest(GPSRecommendationRequest):

    max_wait: int = Field(
        default=35,
        ge=0,
        le=300
    )

    max_walking: int = Field(
        default=15,
        ge=0,
        le=120
    )

class NotificationRequest(GPSOpportunityRequest):
    user_id: str = "karolina"

@app.post("/opportunities/gps")
def gps_opportunities(
    request: GPSOpportunityRequest
):

    location = get_gps_location(request)

    results = find_opportunities(
        park=request.park,
        area=location["area"],
        completed=request.completed,
        max_wait=request.max_wait,
        max_walking=request.max_walking
    )

    return {
        "location": location,
        "count": len(results),
        "opportunities": results[:4]
    }

@app.post("/notifications/check")
def check_notifications(
    request: NotificationRequest
):

    location = get_gps_location(request)

    opportunities = find_opportunities(
        park=request.park,
        area=location["area"],
        completed=request.completed,
        max_wait=request.max_wait,
        max_walking=request.max_walking
    )

    notifications = notification_engine.evaluate(
        opportunities=opportunities,
        user_id=request.user_id
    )

    return {
        "location": location,
        "opportunities_found": len(opportunities),
        "notifications_count": len(notifications),
        "notifications": notifications
    }

@app.post("/notifications/queue-drops")
def check_queue_drop_notifications(
    request: NotificationRequest
):

    location = get_gps_location(request)

    drops = find_queue_drops(
        park=request.park,
        area=location["area"],
        completed=request.completed,
        max_walking=request.max_walking
    )

    notifications = notification_engine.evaluate_queue_drops(
        opportunities=drops,
        user_id=request.user_id
    )

    return {
        "location": location,
        "queue_updates_found": len(drops),
        "notifications_count": len(notifications),
        "notifications": notifications
    }

# ==========================================
# QUEUE MONITOR CONTROL
# ==========================================

@app.get("/monitor/status")
def monitor_status():
    return queue_monitor.status()


@app.post("/monitor/start")
def monitor_start():

    started = queue_monitor.start()

    return {
        "started": started,
        "status": queue_monitor.status()
    }


@app.post("/monitor/stop")
def monitor_stop():

    queue_monitor.stop()

    return {
        "stopped": True,
        "status": queue_monitor.status()
    }

# ==========================================
# VISITOR STATE MODELS
# ==========================================

class VisitRequest(BaseModel):
    user_id: str = Field(min_length=1)
    park: str
    area: str
    completed: list[str] = Field(default_factory=list)
    notifications_enabled: bool = True
    active: bool = True


class CompletedRequest(BaseModel):
    attraction: str = Field(min_length=1)
    park: str | None = None


class ManualVisitLocationRequest(BaseModel):
    park: str = Field(min_length=1)
    area: str = Field(min_length=1)


class VisitLocationRequest(BaseModel):
    park: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def validate_finite_coordinates(cls, value):
        if isinstance(value, bool):
            raise ValueError("GPS coordinates must be numeric.")

        if isinstance(value, (int, float)) and not math.isfinite(value):
            raise ValueError("GPS coordinates must be finite.")

        return value

# ==========================================
# VISITOR STATE ENDPOINTS
# ==========================================

@app.post("/visits")
def create_visit(request: VisitRequest):
    try:
        return save_visit(
            user_id=request.user_id,
            park=request.park,
            area=request.area,
            completed=request.completed,
            notifications_enabled=request.notifications_enabled,
            active=request.active
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@app.get("/visits/{user_id}")
def read_visit(user_id: str):
    visit = get_visit(user_id)

    if visit is None:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )

    return visit


@app.post("/visits/{user_id}/completed")
def complete_attraction(
    user_id: str,
    request: CompletedRequest
):
    try:
        return mark_completed(
            user_id,
            request.attraction, request.park
        )
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@app.delete("/visits/{user_id}/completed")
def reset_park_completed(user_id: str, park: str):
    try:
        return reset_completed(user_id, park)
    except ValueError as error:
        raise HTTPException(status_code=422 if str(error) == "Invalid park" else 404,
                            detail=str(error))


@app.delete("/visits/{user_id}/completed/{activity_id}")
def undo_completed(user_id: str, activity_id: str):
    try:
        return unmark_completed(user_id, activity_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.post("/visits/{user_id}/location")
def update_visit_location(
    user_id: str,
    request: VisitLocationRequest
):
    existing = get_visit(user_id)

    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )

    location = get_gps_location(request)

    try:
        return save_visit_location(
            user_id=user_id,
            park=request.park,
            area=location["area_id"],
            latitude=request.latitude,
            longitude=request.longitude
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@app.post("/visits/{user_id}/location/manual")
def update_manual_visit_location(
    user_id: str,
    request: ManualVisitLocationRequest
):
    if get_visit(user_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )

    try:
        return save_visit_location(
            user_id=user_id,
            park=request.park,
            area=request.area
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )


@app.post("/visits/{user_id}/stop")
def stop_visit(user_id: str):
    existing = get_visit(user_id)

    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE visit_state
            SET active = 0,
                updated_at = ?
            WHERE user_id = ?
            """,
            (utc_now(), user_id)
        )
        connection.commit()

    return get_visit(user_id)

# ==========================================
# VISITOR NOTIFICATIONS
# ==========================================

@app.get("/visits/{user_id}/notifications")
def list_visitor_notifications(
    user_id: str,
    unread_only: bool = False,
    limit: int = 50
):
    visit = get_visit(user_id)

    if visit is None:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )

    notifications = get_notifications(
        user_id=user_id,
        unread_only=unread_only,
        limit=limit
    )

    return {
        "user_id": user_id,
        "count": len(notifications),
        "notifications": notifications
    }


@app.post("/visits/{user_id}/notifications/{notification_id}/read")
def read_visitor_notification(
    user_id: str,
    notification_id: int
):
    visit = get_visit(user_id)

    if visit is None:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )

    success = mark_notification_read(
        user_id,
        notification_id
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    return {
        "user_id": user_id,
        "notification_id": notification_id,
        "is_read": True
    }

@app.get("/location/auto")
def automatic_location(
    latitude: float,
    longitude: float
):
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        raise HTTPException(
            status_code=422,
            detail="Invalid GPS coordinates"
        )

    parks = ["AK", "EPCOT", "HS", "MK"]

    for park in parks:
        location = identify_area(
            park=park,
            latitude=latitude,
            longitude=longitude
        )

        if is_routable_location(location):
            return {
                "status": "success",
                "location": location
            }

    raise HTTPException(
        status_code=404,
        detail="Location is outside registered park areas."
    )
from preferences import preference_catalog, read_preferences, write_preference

@app.get('/preferences/{user_id}/{park}')
def preferences_get(user_id: str, park: Literal['MK','AK','HS','EPCOT']):
    return preference_catalog(park, read_preferences(user_id, park))

class PreferenceChange(BaseModel):
    activity_id: str
    priority: Literal[0,1,2,3]

@app.post('/preferences/{user_id}/{park}')
def preferences_post(user_id: str, park: Literal['MK','AK','HS','EPCOT'], request: PreferenceChange):
    try:
        write_preference(user_id, park, request.activity_id, request.priority)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return {'saved': True}

@app.get('/explore/{park}')
def explore_park(park: Literal['MK','AK','HS','EPCOT']):
    from recommendation import find_wait_data
    from walking_service import resolve_destination
    waits = get_wait_times(park)
    result = []
    for item in preference_catalog(park, {}):
        access = resolve_destination(park, item['name'])
        data = find_wait_data(item['name'], waits) if item['type'] in ('ride','special') else None
        result.append({**item, 'wait_time': data.get('wait_time') if data else None,
            'availability': 'closed' if data and data.get('open') is False else 'open' if data and data.get('open') is True else 'unknown',
            'map_access': {'latitude': access[0][0], 'longitude': access[0][1]} if access else None})
    return result
