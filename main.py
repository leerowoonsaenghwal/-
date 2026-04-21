"""
카페 공명 전체 매장 리뷰 수집 → 분석 → 보고서 생성 → 이메일 발송
실행: python main.py
"""
import asyncio
import json
from datetime import date
from pathlib import Path

from config import STORES
from crawlers.naver import get_naver_reviews
from crawlers.kakao import get_kakao_reviews
from crawlers.delivery import get_baemin_reviews, get_coupang_reviews
from analyzer import analyze_reviews_batch, aggregate_stats
from reporter import generate_html_report, capture_report_image
from mailer import send_report_email

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


async def collect_all_reviews() -> list[dict]:
    """전체 5개 매장 × 4개 플랫폼 리뷰 수집"""
    all_reviews = []

    for store in STORES:
        name = store["name"]
        print(f"\n{'='*40}")
        print(f"[수집 시작] {name}")
        print(f"{'='*40}")

        # 네이버 플레이스
        naver = await get_naver_reviews(store["naver_short"], name)
        all_reviews.extend(naver)

        # 카카오맵
        kakao = await get_kakao_reviews(store["kakao_id"], name)
        all_reviews.extend(kakao)

        # 배달의민족
        baemin = await get_baemin_reviews(store["baemin_name"])
        all_reviews.extend(baemin)

        # 쿠팡이츠
        coupang = await get_coupang_reviews(store["coupang_name"])
        all_reviews.extend(coupang)

        # 매장 간 딜레이 (IP 차단 방지)
        await asyncio.sleep(3)

    print(f"\n[수집 완료] 총 {len(all_reviews)}건")
    return all_reviews


async def main():
    today_str = date.today().strftime("%Y%m%d")

    # 1. 리뷰 수집
    print("\n[1단계] 리뷰 수집 시작...")
    reviews = await collect_all_reviews()

    if not reviews:
        print("[ERROR] 수집된 리뷰가 없습니다.")
        return

    # 수집 결과 저장 (백업)
    raw_path = OUTPUT_DIR / f"reviews_raw_{today_str}.json"
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump(reviews, f, ensure_ascii=False, indent=2)
    print(f"[백업] 원본 데이터 저장: {raw_path}")

    # 2. 감성 분석
    print("\n[2단계] Claude API 감성 분석 중...")
    analyzed = analyze_reviews_batch(reviews)

    # 분석 결과 저장
    analyzed_path = OUTPUT_DIR / f"reviews_analyzed_{today_str}.json"
    with open(analyzed_path, "w", encoding="utf-8") as f:
        json.dump(analyzed, f, ensure_ascii=False, indent=2)

    # 3. 통계 집계
    print("\n[3단계] 통계 집계 중...")
    stats = aggregate_stats(analyzed)

    stats_path = OUTPUT_DIR / f"stats_{today_str}.json"
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    # 4. 보고서 HTML 생성 + 이미지 캡처
    print("\n[4단계] 보고서 이미지 생성 중...")
    html = generate_html_report(stats, analyzed)

    html_path = OUTPUT_DIR / f"report_{today_str}.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    img_path = str(OUTPUT_DIR / f"report_{today_str}.png")
    await capture_report_image(html, img_path)

    # 5. 이메일 발송
    print("\n[5단계] 이메일 발송 중...")
    send_report_email(img_path, stats)

    print(f"\n✅ 완료! 보고서: {img_path}")


if __name__ == "__main__":
    asyncio.run(main())
