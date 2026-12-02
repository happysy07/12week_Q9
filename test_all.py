import asyncio
import json
from fastmcp import Client

URL = "https://mcp-weather-server.fastmcp.app/mcp"


def show(title, tool, args, result):
    print(f"\n=== {title} ===")
    print(f"도구: {tool}")
    print(f"인자: {json.dumps(args, ensure_ascii=False)}")
    print("결과:")
    print(json.dumps(result, ensure_ascii=False, indent=2))


async def call(c, tool, args):
    r = await c.call_tool(tool, args)
    return r.structured_content


async def main():
    async with Client(URL) as c:
        # 도구별 호출 (인자 + 반환 결과)
        a = {"city": "Seoul"}
        show("1-1 geocode_city", "geocode_city", a, await call(c, "geocode_city", a))

        a = {"latitude": 37.5660, "longitude": 126.9784}
        show("1-2 get_forecast", "get_forecast", a, await call(c, "get_forecast", a))
        show("1-3 get_air_quality", "get_air_quality", a, await call(c, "get_air_quality", a))

        # 조회에 실패하는 인자로 호출
        a = {"city": "zzzqqq"}
        show("2-1 실패: 없는 도시", "geocode_city", a, await call(c, "geocode_city", a))
        a = {"latitude": 999, "longitude": 999}
        show("2-2 실패: 잘못된 좌표", "get_forecast", a, await call(c, "get_forecast", a))

        # 추가한 선택적 인자: 사용 
        a = {"latitude": 37.5660, "longitude": 126.9784, "days": 5}
        show("3-1 days=5 사용", "get_forecast", a, await call(c, "get_forecast", a))
        # 추가한 선택적 인자: 생략
        a = {"latitude": 37.5660, "longitude": 126.9784}
        show("3-2 days 생략", "get_forecast", a, await call(c, "get_forecast", a))


asyncio.run(main())