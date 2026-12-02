"""Live weather via Open-Meteo (no API key), returning a structured payload for grounded generation."""

import datetime as dt
import hashlib
import json
import threading
import time

import requests

from ..config import CACHE_DIR, FORECAST_DAYS
from ..dialogue.canonicalize import HOME
from ..knowledge import gazetteer
from ..preprocessing import tamil_stem_candidates, token_script, tokenize

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

PARTS_OF_DAY = {"morning": range(6, 12), "afternoon": range(12, 17), "evening": range(17, 21), "night": range(21, 24)}


class WeatherError(Exception):
    def __init__(self, kind, detail=None):
        super().__init__(kind)
        self.kind, self.detail = kind, detail


class WeatherTool:
    def __init__(self, offline: bool = False, timeout: float = 10.0):
        self.offline = offline
        self.timeout = timeout
        self.gaz = gazetteer()
        self._forecasts = {}
        self._geo_path = CACHE_DIR / "geocode.json"
        self._geo = json.loads(self._geo_path.read_text(encoding="utf-8")) if self._geo_path.exists() else {}
        self._geo_lock = threading.Lock()

    # ---------- places ----------
    def resolve_place(self, place):
        # No city, or "home" with no browser location: ask which city rather than guess one.
        if place is None or place.get("canonical") == HOME:
            raise WeatherError("ask_place", (place or {}).get("surface"))
        canon = place.get("canonical")
        if canon and self.gaz.coords(canon):
            lat, lon = self.gaz.coords(canon)
            names = {l: self.gaz.display(canon, l) for l in ("en", "hi", "ta")}
            return {"canonical": canon, "lat": lat, "lon": lon, "names": names}
        if place.get("lat") is not None and place.get("lon") is not None:  # browser location, or a place resolved earlier
            name = canon or "your location"
            names = place.get("names") or {"en": name, "hi": "आपकी जगह", "ta": "உங்கள் இடம்"}
            return {"canonical": name, "lat": place["lat"], "lon": place["lon"], "names": names, "surface": place.get("surface") or name}
        return self._geocode(place["surface"])

    def _geocode(self, surface):
        if surface in self._geo:
            return self._geo[surface]
        if self.offline:
            raise WeatherError("place_not_found", surface)
        toks = tokenize(surface)
        joined = " ".join(toks)
        queries = [joined]
        if joined and "india" not in joined.lower():
            queries.append(f"{joined}, India")
        if toks and token_script(toks[-1]) == "ta":
            queries += [" ".join(toks[:-1] + [c]) for c in tamil_stem_candidates(toks[-1])[1:]]
        for q in queries:
            try:
                r = requests.get(GEOCODE_URL, params={"name": q, "count": 1, "language": "en"}, timeout=self.timeout)
                r.raise_for_status()
                res = r.json().get("results")
            except requests.RequestException as e:
                raise WeatherError("api", str(e))
            if res:
                g = res[0]
                out = {"canonical": g["name"], "lat": g["latitude"], "lon": g["longitude"], "names": {"en": g["name"], "hi": surface, "ta": surface}}
                with self._geo_lock:  # conversations share this tool; one writer at a time
                    self._geo[surface] = out
                    CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    self._geo_path.write_text(json.dumps(self._geo, ensure_ascii=False, indent=1), encoding="utf-8")
                return out
        raise WeatherError("place_not_found", surface)

    # ---------- forecast ----------
    def _fetch(self, lat, lon):
        key = (round(lat, 3), round(lon, 3))
        hit = self._forecasts.get(key)
        if hit and time.time() - hit[0] < 600:
            return hit[1]
        data = self._mock(lat, lon) if self.offline else self._fetch_api(lat, lon)
        self._forecasts[key] = (time.time(), data)
        return data

    def _fetch_api(self, lat, lon):
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m,precipitation,apparent_temperature,is_day",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,wind_speed_10m_max,sunrise,sunset,uv_index_max",
            "hourly": "temperature_2m,precipitation_probability,weather_code,is_day",
            "timezone": "auto",
            "forecast_days": FORECAST_DAYS,
            "past_days": 1,
        }
        try:
            r = requests.get(FORECAST_URL, params=params, timeout=self.timeout)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            raise WeatherError("api", str(e))

    @staticmethod
    def _mock(lat, lon):
        """Deterministic fake forecast with the Open-Meteo schema, for offline tests and demos."""
        seed = int(hashlib.md5(f"{lat:.2f},{lon:.2f}".encode()).hexdigest(), 16)
        today = dt.date.today()
        days = [today + dt.timedelta(days=i) for i in range(-1, FORECAST_DAYS)]
        codes = [0, 2, 3, 61, 80, 95, 1, 63]
        daily = {
            "time": [], "weather_code": [], "temperature_2m_max": [], "temperature_2m_min": [], "precipitation_probability_max": [],
            "precipitation_sum": [], "wind_speed_10m_max": [], "sunrise": [], "sunset": [], "uv_index_max": [],
        }
        hourly = {"time": [], "temperature_2m": [], "precipitation_probability": [], "weather_code": [], "is_day": []}
        for i, d in enumerate(days):
            s = (seed >> (i % 60)) & 0xFFFF
            code = codes[s % len(codes)]
            tmax = 24 + s % 12
            pop = 70 + s % 30 if code >= 61 else s % 30
            daily["time"].append(d.isoformat())
            daily["weather_code"].append(code)
            daily["temperature_2m_max"].append(float(tmax))
            daily["temperature_2m_min"].append(float(tmax - 6 - s % 4))
            daily["precipitation_probability_max"].append(pop)
            daily["precipitation_sum"].append(round(pop / 20, 1) if code >= 61 else 0.0)
            daily["wind_speed_10m_max"].append(float(8 + s % 20))
            daily["sunrise"].append(f"{d.isoformat()}T06:{10 + s % 20:02d}")
            daily["sunset"].append(f"{d.isoformat()}T18:{5 + s % 30:02d}")
            daily["uv_index_max"].append(float(4 + s % 7))
            for h in range(24):
                hourly["time"].append(f"{d.isoformat()}T{h:02d}:00")
                hourly["temperature_2m"].append(float(tmax - 6 + 6 * (1 - abs(h - 14) / 14)))
                hourly["precipitation_probability"].append(pop)
                hourly["weather_code"].append(code)
                hourly["is_day"].append(1 if 6 <= h < 18 else 0)
        return {
            "timezone": "Asia/Kolkata",
            "current": {
                "time": f"{today.isoformat()}T12:00", "temperature_2m": float(tmax - 2), "relative_humidity_2m": 60 + seed % 30,
                "weather_code": daily["weather_code"][1], "wind_speed_10m": 10.0, "precipitation": 0.0,
                "apparent_temperature": float(tmax - 1), "is_day": 1,
            },
            "daily": daily,
            "hourly": hourly,
        }

    # ---------- query ----------
    def query(self, slots: dict) -> dict:
        place = self.resolve_place(slots.get("place"))
        data = self._fetch(place["lat"], place["lon"])
        daily = data["daily"]
        dates = [dt.date.fromisoformat(d) for d in daily["time"]]
        today = dt.date.fromisoformat(data["current"]["time"][:10])
        t0 = dates.index(today)

        def day(offset):
            i = t0 + offset
            if not 0 <= i < len(dates):
                raise WeatherError("out_of_range", offset)
            return {
                "date": dates[i].isoformat(),
                "offset": offset,
                "weekday": dates[i].weekday(),
                "code": daily["weather_code"][i],
                "tmax": round(daily["temperature_2m_max"][i]),
                "tmin": round(daily["temperature_2m_min"][i]),
                "pop": daily["precipitation_probability_max"][i] or 0,
                "precip": daily["precipitation_sum"][i] or 0.0,
                "wind": round(daily["wind_speed_10m_max"][i]),
            }

        date = slots.get("date") or {"current": True}
        tod = slots.get("timeofday")
        payload = {"place": place, "descriptor": slots.get("descriptor") or "general", "timeofday": tod, "days": [], "current": None, "part": None}

        if "range" in date or "weekend" in date:
            if "weekend" in date:
                sat = (5 - today.weekday()) % 7
                a, b = sat, sat + 1
            else:
                a, b = date["range"]
            b = min(b, len(dates) - t0 - 1)
            payload["kind"] = "range"
            payload["days"] = [day(o) for o in range(a, b + 1)]
            payload["view"] = self._view(data, dates, t0, a, None)
            return payload

        if "weekday" in date:
            offset = (date["weekday"] - today.weekday()) % 7
        else:
            offset = date.get("offset", 0)
        payload["days"] = [day(offset)]

        if tod:
            hours = PARTS_OF_DAY[tod]
            target = dates[t0 + offset].isoformat()
            idx = [i for i, t in enumerate(data["hourly"]["time"]) if t.startswith(target) and int(t[11:13]) in hours]
            h = data["hourly"]
            payload["kind"] = "part"
            payload["part"] = {
                "temp": round(sum(h["temperature_2m"][i] for i in idx) / len(idx)),
                "pop": max((h["precipitation_probability"][i] or 0) for i in idx),
                "code": max(h["weather_code"][i] for i in idx),
            }
        elif date.get("current"):
            c = data["current"]
            payload["kind"] = "current"
            payload["current"] = {
                "temp": round(c["temperature_2m"]),
                "humidity": c["relative_humidity_2m"],
                "code": c["weather_code"],
                "wind": round(c["wind_speed_10m"]),
            }
        else:
            payload["kind"] = "day"
        payload["view"] = self._view(data, dates, t0, offset, tod)
        return payload

    @staticmethod
    def _view(data, dates, t0, offset, tod):
        """Phone-style display data: 24 hourly slots, a 10-day outlook and the day's sun/UV figures.

        Only for the UI. Replies are still rendered from ``days`` / ``current`` / ``part`` above, so this changes
        no answer and no benchmark. Every value is copied from the Open-Meteo response (city-local times).
        """
        cur = data.get("current") or {}
        h = data.get("hourly") or {}
        d = data.get("daily") or {}
        times = h.get("time") or []
        def col(src, key, i, default=None):
            values = src.get(key) or []
            v = values[i] if 0 <= i < len(values) else None
            return default if v is None else v

        focus = dates[min(max(t0 + offset, 0), len(dates) - 1)]
        now_hour = (cur.get("time") or "")[:13]
        start = None
        if offset == 0 and not tod and now_hour:
            start = next((i for i, t in enumerate(times) if t.startswith(now_hour)), None)
        if start is None:
            start = next((i for i, t in enumerate(times) if t.startswith(focus.isoformat())), 0)
        hours = []
        for i in range(start, min(start + 24, len(times))):
            hh = int(times[i][11:13])
            is_day = col(h, "is_day", i)
            hours.append({
                "time": times[i],
                "temp": round(col(h, "temperature_2m", i, 0)),
                "pop": col(h, "precipitation_probability", i, 0) or 0,
                "code": col(h, "weather_code", i, 3),
                "is_day": bool(is_day) if is_day is not None else 6 <= hh < 18,
            })
        outlook = []
        for i in range(t0, min(t0 + 10, len(dates))):
            outlook.append({
                "date": dates[i].isoformat(),
                "offset": i - t0,
                "weekday": dates[i].weekday(),
                "code": col(d, "weather_code", i, 3),
                "tmax": round(col(d, "temperature_2m_max", i, 0)),
                "tmin": round(col(d, "temperature_2m_min", i, 0)),
                "pop": col(d, "precipitation_probability_max", i, 0) or 0,
            })
        fi = dates.index(focus)
        feels = cur.get("apparent_temperature")
        uv = col(d, "uv_index_max", fi)
        return {
            "timezone": data.get("timezone"),
            "now": cur.get("time"),
            "is_day": bool(cur["is_day"]) if cur.get("is_day") is not None else None,
            "current_temp": round(cur["temperature_2m"]) if cur.get("temperature_2m") is not None else None,
            "current_code": cur.get("weather_code"),
            "feels_like": round(feels) if feels is not None else None,
            "humidity": cur.get("relative_humidity_2m"),
            "focus_date": focus.isoformat(),
            "focus_offset": fi - t0,
            "highlight": list(PARTS_OF_DAY[tod]) if tod in PARTS_OF_DAY else [],
            "hours": hours,
            "outlook": outlook,
            "sunrise": col(d, "sunrise", fi),
            "sunset": col(d, "sunset", fi),
            "uv": round(uv, 1) if uv is not None else None,
        }
