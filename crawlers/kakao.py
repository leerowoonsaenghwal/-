"""
카카오맵 리뷰 크롤러
- 카카오맵 내부 API를 통해 리뷰 수집
"""
import asyncio
import aiohttp
from datetime import date


async def get_kakao_reviews(place_id: str, store_name: str, max_reviews: int = 50) -> list[dict]:
    """카카오맵 댓글(리뷰) API 수집"""
    reviews = []
    page = 1
    size = 10

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36",
        "Referer": f"https://place.map.kakao.com/{place_id}",
    }

    async with aiohttp.ClientSession(headers=headers) as session:
        while len(reviews) < max_reviews:
            url = (
                f"https://place.map.kakao.com/m/commentlist/v/"
                f"{place_id}?order=LATEST&page={page}&size={size}"
            )
            try:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        break
                    data = await resp.json(content_type=None)
            except Exception as e:
                print(f"[Kakao] API 오류: {e}")
                break

            comment_list = data.get("comment", {}).get("list", [])
            if not comment_list:
                break

            for item in comment_list:
                text    = item.get("contents", "").strip()
                rating  = item.get("point")
                date_str = item.get("registDt", str(date.today()))[:10]

                if text:
                    reviews.append({
                        "store": store_name,
                        "platform": "kakao",
                        "text": text,
                        "rating": float(rating) if rating else None,
                        "date": date_str,
                    })

            # 마지막 페이지 확인
            total = data.get("comment", {}).get("totalCount", 0)
            if page * size >= total or page * size >= max_reviews:
                break

            page += 1
            await asyncio.sleep(0.5)   # 요청 간 딜레이

    print(f"[Kakao] {store_name}: {len(reviews)}건 수집")
    return reviews
