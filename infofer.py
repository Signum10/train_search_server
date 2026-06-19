# AI generated file that fetches and parses data from infofer website

from __future__ import annotations

import re
from typing import Any

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://mersultrenurilor.infofer.ro"


def get_trains_between_stations(
    departure_station: str,
    arrival_station: str,
    date: str,
) -> list[dict[str, Any]]:
    """
    Example:

    get_trains_between_stations(
        departure_station="Chitila",
        arrival_station="Bucuresti-(toate-statiile)",
        date="18.06.2026"
    )
    """

    session = requests.Session()

    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/149.0.0.0 Safari/537.36"
            )
        }
    )

    # --------------------------------------------------------
    # STEP 1: Open search page
    # --------------------------------------------------------

    search_url = f"{BASE_URL}/ro-RO/Rute-trenuri/" f"{departure_station}/{arrival_station}"

    params = {
        "DepartureDate": date,
        "TimeSelectionId": 0,
        "MinutesInDay": 0,
        "OrderingTypeId": 0,
        "ConnectionsTypeId": 1,
        "BetweenTrainsMinimumMinutes": "",
        "ChangeStationName": "",
    }

    response = session.get(
        search_url,
        params=params,
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser",
    )

    request_token = soup.select_one('input[name="__RequestVerificationToken"]')

    if request_token is None:
        raise RuntimeError("__RequestVerificationToken not found")

    confirmation_key = soup.select_one('input[name="ConfirmationKey"]')

    payload = {
        "ArrivalStationName": arrival_station,
        "ArrivalTrainRunningNumber": "",
        "ChangeStationName": "",
        "ConnectionsTypeId": 1,
        "DepartureDate": date,
        "DepartureStationName": departure_station,
        "DepartureTrainRunningNumber": "",
        "MinutesInDay": 0,
        "OrderingTypeId": 0,
        "TimeSelectionId": 0,
        "ReCaptcha": "",
        "ConfirmationKey": (confirmation_key["value"] if confirmation_key else ""),
        "IsBikesServiceRequired": False,
        "IsOnlineBuyingRequired": False,
        "IsBarRestaurantServiceRequired": False,
        "IsSleeperCouchetteServiceRequired": False,
        "BetweenTrainsMinimumMinutes": "",
        "IsSearchWanted": False,
        "IsReCaptchaFailed": False,
        "__RequestVerificationToken": request_token["value"],
    }

    # --------------------------------------------------------
    # STEP 2: Fetch itineraries
    # --------------------------------------------------------

    response = session.post(
        f"{BASE_URL}/ro-RO/Itineraries/GetItineraries",
        headers={
            "X-Requested-With": "XMLHttpRequest",
            "Referer": response.url,
        },
        data=payload,
    )

    response.raise_for_status()

    return _parse_itineraries(response.text)


def _parse_itineraries(
    html: str,
) -> list[dict[str, Any]]:
    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    results = []

    cards = soup.select('li[id^="li-itinerary-"]')

    for card in cards:
        try:

            # --------------------------------
            # departure/arrival time
            # --------------------------------

            times = []

            for element in card.select(".text-1-4rem"):
                text = element.get_text(strip=True)

                if ":" not in text:
                    continue

                times.append(text.zfill(5))

            if len(times) < 2:
                continue

            departure_time = times[0]
            arrival_time = times[-1]

            # --------------------------------
            # departure/arrival station
            # --------------------------------

            station_names = []

            for element in card.select(".text-1-1rem"):
                text = element.get_text(
                    " ",
                    strip=True,
                )

                if text:
                    station_names.append(text)

            if len(station_names) < 2:
                continue

            departure_station = station_names[0]

            arrival_station = station_names[-1]

            # --------------------------------
            # trip duration
            # --------------------------------

            duration_match = re.search(
                r"(\d+)\s*min",
                card.get_text(
                    " ",
                    strip=True,
                ),
            )

            if duration_match is None:
                continue

            trip_minutes = int(duration_match.group(1))

            # --------------------------------
            # delay
            # --------------------------------

            full_text = card.get_text(
                " ",
                strip=True,
            )

            delay_match = re.search(
                r"\+(\d+)\s*min",
                full_text,
            )

            delay_minutes = int(delay_match.group(1)) if delay_match else 0

            # --------------------------------
            # train category
            # --------------------------------

            category_element = card.select_one('[class^="span-train-category"]')

            if category_element is None:
                continue

            train_category = category_element.get_text(strip=True)

            # --------------------------------
            # train number
            # --------------------------------

            train_number = None

            for link in card.select('a[href*="/Tren/"]'):
                text = link.get_text(strip=True)

                if text.isdigit():
                    train_number = text
                    break

            if train_number is None:
                continue

            # --------------------------------
            # operator
            # --------------------------------

            train_operator = card.select_one(".col-8.col-sm-4 .text-0-8rem").get_text(strip=True)

            # --------------------------------
            # intermediate stops
            # --------------------------------

            stops_container = card.select_one('[id^="div-itinerary-part-"][id$="-stations"]')

            trip_stops = 0

            if stops_container:
                stop_names = stops_container.select(".col-9.color-blue")
                trip_stops = len(stop_names)

            results.append(
                {
                    "departure_time": departure_time,
                    "departure_station": departure_station,
                    "arrival_time": arrival_time,
                    "arrival_station": arrival_station,
                    "trip_stops": trip_stops,
                    "trip_minutes": trip_minutes,
                    "delay_minutes": delay_minutes,
                    "train_operator": train_operator,
                    "train_category": train_category,
                    "train_number": train_number,
                }
            )

        except Exception as exc:
            print(f"Could not parse itinerary: {exc}")

    return results
