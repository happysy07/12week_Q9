"""날씨·대기질 MCP 서버 (Open-Meteo 공개 API 사용, API 키 불필요)

도구 조합 흐름:  geocode_city -> get_forecast / get_air_quality
"""
import httpx
from fastmcp import FastMCP

mcp = FastMCP("weather-air-mcp")

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TIMEOUT = 10.0


def _get(url: str, params: dict) -> dict:
    r = httpx.get(url, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def _error(msg: str) -> dict:
    # 예외를 밖으로 던지지 않고 구조화된 오류로 반환 -> 서버/전체 응답이 중단되지 않음
    return {"ok": False, "error": msg}


def _check_coords(lat: float, lon: float):
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return _error(f"좌표 범위 오류: latitude={lat}, longitude={lon}")
    return None


@mcp.tool
def geocode_city(city: str) -> dict:
    """도시 이름을 위도/경도로 변환한다.

    사용 상황: 날씨나 대기질을 조회하기 전에 도시의 좌표가 필요할 때 가장 먼저 호출한다.
    또는 사용자가 도시의 위치(좌표, 국가, 시간대)를 물을 때.

    Args:
        city: 도시 이름 (예: "Seoul", "Busan", "Tokyo"). 영문 권장.

    Returns:
        {"ok": True, "results": [{"name", "country", "latitude", "longitude", "timezone"}]}
        검색 결과가 없거나 실패하면 {"ok": False, "error": "..."}.
    """
    try:
        if not city or not city.strip():
            return _error("city가 비어 있습니다.")
        data = _get(GEO_URL, {"name": city.strip(), "count": 3, "language": "en"})
        results = data.get("results") or []
        if not results:
            return _error(f"'{city}'에 해당하는 도시를 찾지 못했습니다.")
        return {
            "ok": True,
            "results": [
                {
                    "name": r.get("name"),
                    "country": r.get("country"),
                    "latitude": r.get("latitude"),
                    "longitude": r.get("longitude"),
                    "timezone": r.get("timezone"),
                }
                for r in results
            ],
        }
    except Exception as e:
        return _error(f"geocode_city 실패: {type(e).__name__}: {e}")


@mcp.tool
def get_forecast(latitude: float, longitude: float, days: int = 3) -> dict:
    """좌표 기준 향후 일별 날씨 예보(최고/최저 기온, 강수량)를 조회한다.

    사용 상황: 사용자가 특정 지역의 날씨, 기온, 비 소식을 물을 때.
    도시 이름만 아는 경우 geocode_city 결과의 latitude/longitude를 넣는다.

    Args:
        latitude: 위도 (-90 ~ 90)
        longitude: 경도 (-180 ~ 180)
        days: 예보 일수 (1~7, 선택 사항, 생략 시 3일)

    Returns:
        {"ok": True, "timezone", "days": [{"date", "temp_max_c", "temp_min_c", "precipitation_mm"}]}
        실패하면 {"ok": False, "error": "..."}.
    """
    try:
        if not (1 <= days <= 7):
            return _error("days는 1~7 사이여야 합니다.")
        bad = _check_coords(latitude, longitude)
        if bad:
            return bad
        data = _get(FORECAST_URL, {
            "latitude": latitude, "longitude": longitude,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "auto", "forecast_days": days,
        })
        d = data["daily"]
        result_days = [
            {
                "date": d["time"][i],
                "temp_max_c": d["temperature_2m_max"][i],
                "temp_min_c": d["temperature_2m_min"][i],
                "precipitation_mm": d["precipitation_sum"][i],
            }
            for i in range(len(d["time"]))
        ]
        return {"ok": True, "timezone": data.get("timezone"), "days": result_days}
    except Exception as e:
        return _error(f"get_forecast 실패: {type(e).__name__}: {e}")


@mcp.tool
def get_air_quality(latitude: float, longitude: float) -> dict:
    """좌표 기준 현재 대기질(PM2.5, PM10, US AQI)을 조회한다.

    사용 상황: 사용자가 미세먼지, 공기 질, 마스크 필요 여부를 물을 때.
    도시 이름만 아는 경우 geocode_city 결과의 좌표를 넣는다.

    Args:
        latitude: 위도 (-90 ~ 90)
        longitude: 경도 (-180 ~ 180)

    Returns:
        {"ok": True, "time", "pm2_5", "pm10", "us_aqi"}  (pm 단위: μg/m³)
        실패하면 {"ok": False, "error": "..."}.
    """
    try:
        bad = _check_coords(latitude, longitude)
        if bad:
            return bad
        data = _get(AIR_URL, {
            "latitude": latitude, "longitude": longitude,
            "current": "pm2_5,pm10,us_aqi", "timezone": "auto",
        })
        c = data["current"]
        return {"ok": True, "time": c.get("time"), "pm2_5": c.get("pm2_5"),
                "pm10": c.get("pm10"), "us_aqi": c.get("us_aqi")}
    except Exception as e:
        return _error(f"get_air_quality 실패: {type(e).__name__}: {e}")


if __name__ == "__main__":
    mcp.run()