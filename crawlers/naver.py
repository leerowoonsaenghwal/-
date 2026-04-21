"""
네이버 플레이스 리뷰 크롤러
- 단축 URL → place_id 리다이렉트 추출 → 방문자 리뷰 수집
"""
import asyncio
import re
from datetime import date
from playwright.async_api import async_playwright

async def resolve_naver_place_id(short_code: str) -> str | None:
    """단축 URL(naver.me/xxx)에서 실제 place_id 추출"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(f"https://naver.me/{short_code}", wait_until="networkidle")
        url = page.url
        await browser.close()

    # URL 패턴: /place/12345678 또는 ?entry=plt&placeId=12345678
    m = re.search(r"/place/(\d+)", url) or re.search(r"placeId=(\d+)", url)
    return m.group(1) if m else None


async def get_naver_reviews(short_code: str, store_name: str, max_reviews: int = 50) -> list[dict]:
    """네이버 플레이스 방문자 리뷰 수집"""
    place_id = await resolve_naver_place_id(short_code)
    if not place_id:
        print(f"[Naver] {store_name}: place_id 추출 실패")
        return []

    reviews = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        # 방문자 리뷰 탭으로 직접 이동
        review_url = f"https://m.place.naver.com/restaurant/{place_id}/review/visitor"
        await page.goto(review_url, wait_until="domcontentloaded")
        await asyncio.sleep(2)

        # 더보기 클릭으로 리뷰 로드
        for _ in range(5):
            try:
                more_btn = await page.query_selector("a.place_section_more, button.place_section_more")
                if more_btn:
                    await more_btn.click()
                    await asyncio.sleep(1.5)
                else:
                    break
            except Exception:
                break

        # 리뷰 파싱
        items = await page.query_selector_all("li.place_review_list_item, div.pui__vn15t2")
        for item in items[:max_reviews]:
            try:
                text_el  = await item.query_selector("span.pui__xnkjns, div.pui__vn15t2 span")
                date_el  = await item.query_selector("span.pui__nn9YEk time, time")
                rating_el = await item.query_selector("span.pui__P4MIo5")

                text    = (await text_el.inner_text()).strip()  if text_el  else ""
                date_str = (await date_el.get_attribute("datetime") or
                            await date_el.inner_text()).strip() if date_el else str(date.today())
                rating  = None
                if rating_el:
                    raw = (await rating_el.inner_text()).strip()
                    m = re.search(r"[\d.]+", raw)
                    rating = float(m.group()) if m else None

                if text:
                    reviews.append({
                        "store": store_name,
                        "platform": "naver",
                        "text": text,
                        "rating": rating,
                        "date": date_str[:10],
                    })
            except Exception as e:
                print(f"[Naver] 파싱 오류: {e}")
                continue

        await browser.close()

    print(f"[Naver] {store_name}: {len(reviews)}건 수집")
    return reviews
