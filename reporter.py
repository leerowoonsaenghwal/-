"""
보고서 HTML 생성 + Playwright로 이미지 캡처
"""
import asyncio
from datetime import date
from pathlib import Path
from playwright.async_api import async_playwright

PLATFORM_COLORS = {
    "naver":   "#03C75A",
    "kakao":   "#FFCD00",
    "baemin":  "#2AC1BC",
    "coupang": "#C00000",
}
PLATFORM_LABELS = {
    "naver": "네이버", "kakao": "카카오",
    "baemin": "배민", "coupang": "쿠팡이츠"
}


def _bar(pct: int, color: str) -> str:
    return (
        f'<div style="flex:1;height:5px;border-radius:3px;'
        f'background:#eee;overflow:hidden;">'
        f'<div style="width:{pct}%;height:100%;background:{color};border-radius:3px;"></div>'
        f'</div>'
    )


def _platform_cell(plat: str, plat_data: dict) -> str:
    total = plat_data.get("total", 0)
    if total == 0:
        return f'''<div style="background:#f8f8f8;border-radius:8px;padding:8px 10px;">
            <p style="font-size:11px;color:#999;margin:0 0 4px;">
              <span style="display:inline-block;width:6px;height:6px;border-radius:50%;
                background:{PLATFORM_COLORS.get(plat,'#ccc')};margin-right:4px;"></span>
              {PLATFORM_LABELS.get(plat, plat)}
            </p>
            <p style="font-size:11px;color:#bbb;margin:0;">데이터 없음</p>
          </div>'''

    pos = round(plat_data.get("positive", 0) / total * 100)
    neg = round(plat_data.get("negative", 0) / total * 100)
    alert_style = "border:1px solid #F5C4B3;" if neg >= 35 else "border:1px solid transparent;"

    return f'''<div style="background:#f8f8f8;border-radius:8px;padding:8px 10px;{alert_style}">
        <p style="font-size:11px;color:#666;margin:0 0 5px;display:flex;align-items:center;gap:4px;">
          <span style="display:inline-block;width:6px;height:6px;border-radius:50%;
            background:{PLATFORM_COLORS.get(plat,'#ccc')};"></span>
          {PLATFORM_LABELS.get(plat, plat)}
          <span style="margin-left:auto;font-size:10px;color:#999;">{total}건</span>
        </p>
        <div style="display:flex;align-items:center;gap:5px;margin-bottom:3px;">
          {_bar(pos, '#1D9E75')}
          <span style="font-size:10px;color:#0F6E56;min-width:28px;text-align:right;">{pos}%</span>
        </div>
        <div style="display:flex;align-items:center;gap:5px;">
          {_bar(neg, '#D85A30')}
          <span style="font-size:10px;color:#993C1D;min-width:28px;text-align:right;">{neg}%{'▲' if neg >= 35 else ''}</span>
        </div>
      </div>'''


def _store_card(store_name: str, s: dict, rank: int) -> str:
    pos_rate   = s.get("pos_rate", 0)
    neg_rate   = s.get("neg_rate", 0)
    avg_rating = s.get("avg_rating") or "-"
    total      = s.get("total", 0)
    initials   = store_name[:2]

    avatar_colors = [
        ("#E6F1FB","#0C447C"), ("#E1F5EE","#085041"),
        ("#EEEDFE","#3C3489"), ("#FAEEDA","#633806"), ("#FAECE7","#712B13"),
    ]
    bg, fg = avatar_colors[(rank - 1) % len(avatar_colors)]

    rank_badge = ""
    if neg_rate >= 35:
        rank_badge = '<span style="font-size:10px;padding:2px 7px;border-radius:10px;background:#FAECE7;color:#993C1D;margin-left:6px;">주의</span>'
    elif rank == 1:
        rank_badge = '<span style="font-size:10px;padding:2px 7px;border-radius:10px;background:#FAEEDA;color:#633806;margin-left:6px;">1위</span>'

    rating_color = "#0F6E56" if float(avg_rating) >= 4.0 else "#993C1D" if avg_rating != "-" and float(avg_rating) < 3.5 else "#888"

    plat_cells = "".join(
        _platform_cell(plat, s.get("by_platform", {}).get(plat, {}))
        for plat in ["naver", "kakao", "baemin", "coupang"]
    )

    return f'''
    <div style="background:#fff;border:0.5px solid #e5e5e5;border-radius:12px;padding:14px 16px;margin-bottom:12px;">
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:12px;">
        <div style="width:32px;height:32px;border-radius:50%;background:{bg};
          display:flex;align-items:center;justify-content:center;
          font-size:12px;font-weight:500;color:{fg};flex-shrink:0;">{initials}</div>
        <span style="font-size:14px;font-weight:500;color:#111;">{store_name}</span>
        {rank_badge}
        <span style="margin-left:auto;font-size:12px;color:#888;">{total}건
          <span style="color:{rating_color};font-weight:500;margin-left:6px;">{avg_rating}★</span>
        </span>
      </div>
      <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;">
        {plat_cells}
      </div>
    </div>'''


def generate_html_report(stats: dict, reviews: list[dict]) -> str:
    today = date.today().strftime("%Y년 %m월 %d일")
    total    = stats["total"]
    pos_rate = round(stats["positive"] / total * 100) if total else 0
    neg_rate = round(stats["negative"] / total * 100) if total else 0
    avg_r    = stats.get("avg_rating") or "-"

    # 알림 박스 (부정 급증 감지)
    alerts = []
    for store_name, s in stats["by_store"].items():
        for plat, pd in s.get("by_platform", {}).items():
            if pd.get("total", 0) > 0:
                neg_p = pd.get("negative", 0) / pd["total"] * 100
                if neg_p >= 35:
                    alerts.append(
                        f"<strong>{store_name}</strong>의 "
                        f"{PLATFORM_LABELS.get(plat, plat)} 부정 비율이 "
                        f"{round(neg_p)}%로 높습니다. 리뷰 확인이 필요합니다."
                    )

    alert_html = ""
    if alerts:
        items = "".join(f'<p style="margin:3px 0;font-size:13px;color:#712B13;">⚑ {a}</p>' for a in alerts)
        alert_html = f'''
        <div style="background:#FAECE7;border:0.5px solid #F5C4B3;border-radius:8px;
          padding:10px 14px;margin-bottom:20px;">{items}</div>'''

    # 매장 카드 (긍정률 순 정렬)
    sorted_stores = sorted(stats["by_store"].items(),
                           key=lambda x: x[1].get("pos_rate", 0), reverse=True)
    store_cards = "".join(
        _store_card(name, s, rank + 1)
        for rank, (name, s) in enumerate(sorted_stores)
    )

    # 키워드 섹션
    def kw_chips(kws, cls):
        colors = {"pos": ("#E1F5EE", "#0F6E56"), "neg": ("#FAECE7", "#993C1D")}
        bg, fg = colors.get(cls, ("#f0f0f0", "#333"))
        return "".join(
            f'<span style="font-size:11px;padding:3px 10px;border-radius:20px;'
            f'background:{bg};color:{fg};">{kw} ({cnt})</span>'
            for kw, cnt in kws
        )

    pos_chips = kw_chips(stats["top_positive_keywords"], "pos")
    neg_chips = kw_chips(stats["top_negative_keywords"], "neg")

    # 대표 부정 리뷰 샘플
    neg_samples = [r for r in reviews if r.get("sentiment") == "negative"][:3]
    sample_html = ""
    for r in neg_samples:
        plat_label = PLATFORM_LABELS.get(r["platform"], r["platform"])
        rating_str = f"★{r['rating']}" if r.get("rating") else ""
        sample_html += f'''
        <div style="background:#fff;border:0.5px solid #e5e5e5;border-radius:10px;
          padding:12px 14px;margin-bottom:8px;">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">
            <span style="font-size:11px;padding:2px 8px;border-radius:20px;
              background:#FAECE7;color:#993C1D;">부정</span>
            <span style="font-size:11px;color:#888;">{r["store"]} · {plat_label} {rating_str}</span>
          </div>
          <p style="font-size:13px;color:#333;margin:0;line-height:1.6;">{r["text"][:150]}</p>
        </div>'''

    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif;
    background: #f5f5f5; padding: 0; }}
  .page {{ max-width: 780px; margin: 0 auto; background: #f5f5f5; padding: 28px 24px; }}
  .card {{ background: #fff; border-radius: 16px; padding: 24px; margin-bottom: 16px; }}
</style>
</head>
<body>
<div class="page">

  <!-- 헤더 -->
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:flex-start;">
      <div>
        <h1 style="font-size:20px;font-weight:500;color:#111;margin-bottom:4px;">
          카페 공명 · 전체 매장 일일 리뷰 보고서</h1>
        <p style="font-size:13px;color:#888;">{today} · 5개 매장 · 4개 플랫폼</p>
      </div>
      <span style="font-size:11px;padding:3px 10px;border-radius:20px;
        background:#E6F1FB;color:#0C447C;font-weight:500;">AI 분석</span>
    </div>
  </div>

  <!-- 지표 카드 -->
  <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:16px;">
    {''.join(f"""<div style="background:#fff;border-radius:12px;padding:14px 16px;">
      <p style="font-size:12px;color:#888;margin-bottom:5px;">{label}</p>
      <p style="font-size:22px;font-weight:500;color:{color};">{value}</p>
      <p style="font-size:11px;color:#aaa;margin-top:3px;">{sub}</p>
    </div>""" for label, value, color, sub in [
        ("총 수집 리뷰", f"{total:,}", "#111", "5개 매장 합산"),
        ("긍정 비율", f"{pos_rate}%", "#0F6E56", f"{stats['positive']:,}건"),
        ("부정 비율", f"{neg_rate}%", "#993C1D", f"{stats['negative']:,}건"),
        ("평균 평점", str(avg_r), "#111", "/ 5.0"),
    ])}
  </div>

  <!-- 알림 -->
  {alert_html}

  <!-- 매장별 현황 -->
  <div class="card" style="margin-bottom:16px;">
    <p style="font-size:14px;font-weight:500;color:#111;margin-bottom:14px;">매장별 플랫폼 현황</p>
    {store_cards}
  </div>

  <!-- 키워드 -->
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px;">
    <div class="card">
      <p style="font-size:12px;font-weight:500;color:#0F6E56;margin-bottom:8px;">긍정 키워드 TOP 8</p>
      <div style="display:flex;flex-wrap:wrap;gap:5px;">{pos_chips}</div>
    </div>
    <div class="card">
      <p style="font-size:12px;font-weight:500;color:#993C1D;margin-bottom:8px;">부정 키워드 TOP 8</p>
      <div style="display:flex;flex-wrap:wrap;gap:5px;">{neg_chips}</div>
    </div>
  </div>

  <!-- 부정 리뷰 샘플 -->
  {'<div class="card"><p style="font-size:14px;font-weight:500;color:#111;margin-bottom:12px;">주요 부정 리뷰 샘플</p>' + sample_html + '</div>' if sample_html else ''}

  <!-- 푸터 -->
  <p style="font-size:12px;color:#aaa;text-align:center;margin-top:8px;">
    매일 오전 8:00 자동 생성 · Claude AI 감성 분석</p>

</div>
</body>
</html>'''


async def capture_report_image(html_content: str, output_path: str = "report.png") -> str:
    """HTML 보고서를 PNG 이미지로 캡처"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 830, "height": 1200})
        await page.set_content(html_content)
        await asyncio.sleep(0.5)   # 렌더링 대기

        # 전체 페이지 높이로 스크린샷
        await page.screenshot(path=output_path, full_page=True)
        await browser.close()

    print(f"[Report] 이미지 저장: {output_path}")
    return output_path
