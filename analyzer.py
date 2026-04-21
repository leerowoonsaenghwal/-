"""
Claude API를 사용한 리뷰 감성 분석
- 배치 처리로 API 호출 최소화
- 긍정/부정/중립 분류 + 키워드 추출
"""
import json
import anthropic
from config import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """당신은 카페 리뷰 분석 전문가입니다.
주어진 리뷰 목록을 분석하여 반드시 아래 JSON 형식으로만 응답하세요.
다른 텍스트나 마크다운은 절대 포함하지 마세요.

응답 형식:
[
  {
    "index": 0,
    "sentiment": "positive" | "negative" | "neutral",
    "score": 1~5 (감성 강도),
    "keywords": ["키워드1", "키워드2"],
    "summary": "한 줄 요약 (20자 이내)"
  }
]"""


def analyze_reviews_batch(reviews: list[dict], batch_size: int = 20) -> list[dict]:
    """리뷰를 배치로 나눠 Claude API 감성 분석 수행"""
    analyzed = []

    for i in range(0, len(reviews), batch_size):
        batch = reviews[i:i + batch_size]

        # 리뷰 텍스트만 추출해 프롬프트 구성
        review_texts = "\n".join(
            f"[{j}] {r['text'][:200]}"  # 텍스트 길이 제한
            for j, r in enumerate(batch)
        )

        try:
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                system=SYSTEM_PROMPT,
                messages=[{
                    "role": "user",
                    "content": f"다음 카페 리뷰들을 분석해주세요:\n\n{review_texts}"
                }]
            )

            raw = response.content[0].text.strip()
            results = json.loads(raw)

            for result in results:
                idx = result.get("index", 0)
                if idx < len(batch):
                    enriched = {**batch[idx], **{
                        "sentiment": result.get("sentiment", "neutral"),
                        "sentiment_score": result.get("score", 3),
                        "keywords": result.get("keywords", []),
                        "summary": result.get("summary", ""),
                    }}
                    analyzed.append(enriched)

        except json.JSONDecodeError as e:
            print(f"[Analyze] JSON 파싱 오류 (배치 {i}~{i+batch_size}): {e}")
            # 실패한 배치는 neutral로 폴백
            for r in batch:
                analyzed.append({**r, "sentiment": "neutral",
                                  "sentiment_score": 3, "keywords": [], "summary": ""})
        except Exception as e:
            print(f"[Analyze] API 오류: {e}")

    print(f"[Analyze] 총 {len(analyzed)}건 분석 완료")
    return analyzed


def aggregate_stats(reviews: list[dict]) -> dict:
    """분석 결과 집계 - 전체 및 매장/플랫폼별"""
    from collections import Counter, defaultdict

    stats = {
        "total": len(reviews),
        "positive": sum(1 for r in reviews if r.get("sentiment") == "positive"),
        "negative": sum(1 for r in reviews if r.get("sentiment") == "negative"),
        "neutral":  sum(1 for r in reviews if r.get("sentiment") == "neutral"),
        "avg_rating": None,
        "by_store": {},
        "by_platform": {},
        "top_positive_keywords": [],
        "top_negative_keywords": [],
    }

    # 평균 평점
    rated = [r["rating"] for r in reviews if r.get("rating")]
    if rated:
        stats["avg_rating"] = round(sum(rated) / len(rated), 1)

    # 매장별 집계
    by_store = defaultdict(lambda: {"total": 0, "positive": 0, "negative": 0,
                                     "neutral": 0, "ratings": [], "by_platform": {}})
    for r in reviews:
        s = by_store[r["store"]]
        s["total"] += 1
        s[r.get("sentiment", "neutral")] += 1
        if r.get("rating"):
            s["ratings"].append(r["rating"])

        # 매장 × 플랫폼별
        plat = r["platform"]
        if plat not in s["by_platform"]:
            s["by_platform"][plat] = {"total": 0, "positive": 0, "negative": 0, "neutral": 0}
        sp = s["by_platform"][plat]
        sp["total"] += 1
        sp[r.get("sentiment", "neutral")] += 1

    for store_name, s in by_store.items():
        pos_rate = round(s["positive"] / s["total"] * 100) if s["total"] else 0
        neg_rate = round(s["negative"] / s["total"] * 100) if s["total"] else 0
        avg      = round(sum(s["ratings"]) / len(s["ratings"]), 1) if s["ratings"] else None
        stats["by_store"][store_name] = {
            "total": s["total"],
            "positive": s["positive"],
            "negative": s["negative"],
            "neutral": s["neutral"],
            "pos_rate": pos_rate,
            "neg_rate": neg_rate,
            "avg_rating": avg,
            "by_platform": s["by_platform"],
        }

    # 플랫폼별 집계
    by_platform = defaultdict(lambda: {"total": 0, "positive": 0, "negative": 0})
    for r in reviews:
        bp = by_platform[r["platform"]]
        bp["total"] += 1
        bp[r.get("sentiment", "neutral")] += 1
    stats["by_platform"] = dict(by_platform)

    # 키워드 집계
    pos_kws = Counter()
    neg_kws = Counter()
    for r in reviews:
        kws = r.get("keywords", [])
        if r.get("sentiment") == "positive":
            pos_kws.update(kws)
        elif r.get("sentiment") == "negative":
            neg_kws.update(kws)

    stats["top_positive_keywords"] = pos_kws.most_common(8)
    stats["top_negative_keywords"] = neg_kws.most_common(8)

    return stats
