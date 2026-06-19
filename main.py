from datetime import datetime, timezone

from cachetools import TTLCache
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from infofer import get_trains_between_stations

app = FastAPI(
    title="Train Search API",
    version="1.0.0",
)

# Cache results for 60 seconds
# Maximum 1000 different queries stored simultaneously
cache = TTLCache(maxsize=1000, ttl=60)


class TrainSearchRequest(BaseModel):
    departure_station: str
    arrival_station: str
    date: str

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        try:
            datetime.strptime(value, "%d.%m.%Y")
        except ValueError:
            raise ValueError("date must be in dd.mm.yyyy format")

        return value


class TrainResult(BaseModel):
    departure_time: str
    departure_station: str

    arrival_time: str
    arrival_station: str

    trip_stops: int
    trip_minutes: int
    delay_minutes: int

    train_operator: str
    train_category: str
    train_number: str


class TrainSearchResponse(BaseModel):
    populated_at_utc: str
    trains: list[TrainResult]


@app.post(
    "/trains/search",
    response_model=TrainSearchResponse,
)
def search_trains(request: TrainSearchRequest):
    cache_key = (
        request.departure_station,
        request.arrival_station,
        request.date,
    )

    cached = cache.get(cache_key)

    if cached is not None:
        return cached

    try:
        trains = get_trains_between_stations(
            departure_station=request.departure_station,
            arrival_station=request.arrival_station,
            date=request.date,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch train data: {exc}",
        ) from exc

    response = {
        "populated_at_utc": datetime.now(timezone.utc).isoformat(),
        "trains": trains,
    }

    cache[cache_key] = response

    return response
