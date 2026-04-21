"""
배달의민족 / 쿠팡이츠 리뷰 크롤러
- 두 플랫폼 모두 앱 기반이므로 Playwright 모바일 에뮬레이션 사용
- 로그인이 필요한 경우 쿠키를 직접 설정해야 합니다
"""
import asyncio
import re
from datetime import date
from playwright.async_api import async_playwright


# ─── 배달의민족 ────────────────────────────────────────────
async def get_baemin_reviews(store_name: str, max_reviews: int = 30) -> list[dict]:
    """
    배달의민족 리뷰 수집
    ⚠️  배민 웹(baemin.com) 가게 검색 → 리뷰 탭 파싱
    실제 store_id는 검색으로 자동 탐색
    """
    reviews = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 "
                       "Mobile/15E148 Safari/604.1",
            viewport={"width": 390, "height": 844},
        )
        page = await context.new_page()

        # 배민 모바일 검색
        search_url = f"https://www.baemin.com/search?keyword={store_name}"
        await page.goto(search_url, wait_until="domcontentloaded")
        await asyncio.sleep(2)

        # 첫 번째 검색 결과 클릭
        try:
            first = await page.query_selector("ul.storeList li:first-child a, div.shop_name")
            if first:
                await first.click()
                await asyncio.sleep(2)

                # 리뷰 탭 클릭
                review_tab = await page.query_selector("button[data-tab='review'], a[href*='review']")
                if review_tab:
                    await review_tab.click()
                    await asyncio.sleep(1.5)

                    # 리뷰 파싱
                    items = await page.query_selector_all("li.review_item, div.review_content")
                    for item in items[:max_reviews]:
                        try:
                            text_el   = await item.query_selector("p.review_text, span.review_body")
                            rating_el = await item.query_selector("span.star_score, em.score")
                            date_el   = await item.query_selector("span.review_date, time")

                            text    = (await text_el.inner_text()).strip()   if text_el   else ""
                            date_str = (await date_el.inner_text()).strip()  if date_el   else str(date.today())
                            rating  = None
                            if rating_el:
                                m = re.search(r"[\d.]+", await rating_el.inner_text())
                                rating = float(m.group()) if m else None

                            if text:
                                reviews.append({
                                    "store": store_name,
                                    "platform": "baemin",
                                    "text": text,
                                    "rating": rating,
                                    "date": date_str[:10],
                                })
                        except Exception:
                            continue
        except Exception as e:
            print(f"[Baemin] {store_name} 수집 오류: {e}")

        await browser.close()

    print(f"[Baemin] {store_name}: {len(reviews)}건 수집")
    return reviews


# ─── 쿠팡이츠 ─────────────────────────────────────────────
async def get_coupang_reviews(store_name: str, max_reviews: int = 30) -> list[dict]:
    """
    쿠팡이츠 리뷰 수집
    ⚠️  쿠팡이츠는 로그인 필요 → cookies.json 파일에 세션 쿠키 저장 후 사용
    cookies.json 생성 방법: 브라우저 개발자도구 → Application → Cookies 복사
    """
    import json, os
    reviews = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 "
                       "Mobile/15E148 Safari/604.1",
            viewport={"width": 390, "height": 844},
        )

        # 저장된 쿠키 로드 (있을 경우)
        cookies_path = os.path.join(os.path.dirname(__file__), "../cookies_coupang.json")
        if os.path.exists(cookies_path):
            with open(cookies_path) as f:
                cookies = json.load(f)
            await context.add_cookies(cookies)

        page = await context.new_page()

        try:
            search_url = f"https://m.coupangeats.com/search?keyword={store_name}"
            await page.goto(search_url, wait_until="domcontentloaded")
            await asyncio.sleep(2)

            first = await page.query_selector("div.RestaurantCard, li.restaurant-item:first-child")
            if first:
                await first.click()
                await asyncio.sleep(2)

                # 리뷰 더보기
                for _ in range(3):
                    more = await page.query_selector("button.review-more, a.btn_more_review")
                    if more:
                        await more.click()
                        await asyncio.sleep(1)
                    else:
                        break

                items = await page.query_selector_all("li.ReviewItem, div.review-item")
                for item in items[:max_reviews]:
                    try:
                        text_el   = await item.query_selector("p.ReviewItem__contents, span.review-text")
                        rating_el = await item.query_selector("span.ReviewItem__rating, em.score")
                        date_el   = await item.query_selector("span.ReviewItem__date, time")

                        text    = (await text_el.inner_text()).strip()  if text_el   else ""
                        date_str = (await date_el.inner_text()).strip() if date_el   else str(date.today())
                        rating  = None
                        if rating_el:
                            m = re.search(r"[\d.]+", await rating_el.inner_text())
                            rating = float(m.group()) if m else None

                        if text:
                            reviews.append({
                                "store": store_name,
                                "platform": "coupang",
                                "text": text,
                                "rating": rating,
                                "date": date_str[:10],
                            })
                    except Exception:
                        continue
        except Exception as e:
            print(f"[Coupang] {store_name} 수집 오류: {e}")

        await browser.close()

    print(f"[Coupang] {store_name}: {len(reviews)}건 수집")
    return reviews
