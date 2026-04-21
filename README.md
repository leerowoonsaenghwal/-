# 카페 공명 리뷰 자동화 시스템

5개 매장 × 4개 플랫폼 리뷰를 매일 수집하여 하나의 보고서 이미지로 생성합니다.

## 파일 구조

```
cafe_review_crawler/
├── config.py              ← 매장 정보 & API 키 설정
├── main.py                ← 메인 실행 파일
├── analyzer.py            ← Claude API 감성 분석
├── reporter.py            ← HTML 보고서 생성 + 이미지 캡처
├── mailer.py              ← 이메일 발송
├── crawlers/
│   ├── naver.py           ← 네이버 플레이스 크롤러
│   ├── kakao.py           ← 카카오맵 크롤러
│   └── delivery.py        ← 배달의민족 / 쿠팡이츠 크롤러
├── .github/workflows/
│   └── daily_report.yml   ← GitHub Actions 자동화
└── output/                ← 생성된 보고서 저장 폴더
```

## 설치 및 실행

### 1. 의존성 설치
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. config.py 설정
```python
ANTHROPIC_API_KEY = "sk-ant-..."      # Anthropic 콘솔에서 발급
SMTP_EMAIL        = "your@gmail.com"
SMTP_PASSWORD     = "앱 비밀번호"      # Gmail 앱 비밀번호 사용
REPORT_TO         = "받는사람@email.com"
```
⚠️ 마곡책빵 네이버 단축 URL을 올바른 값으로 교체하세요.

### 3. 로컬 실행
```bash
cd cafe_review_crawler
python main.py
```

### 4. GitHub Actions 자동화

1. GitHub에 이 프로젝트를 push
2. Settings → Secrets → Actions에 아래 4개 시크릿 추가:
   - `ANTHROPIC_API_KEY`
   - `SMTP_EMAIL`
   - `SMTP_PASSWORD`
   - `REPORT_TO`
3. 매일 오전 8시(KST) 자동 실행됩니다.

## 주의사항

- 배달의민족, 쿠팡이츠는 로그인이 필요할 수 있습니다.
  쿠팡이츠의 경우 `cookies_coupang.json` 파일에 로그인 세션 쿠키를 저장하면 됩니다.
- 각 플랫폼의 이용약관을 준수하세요.
- 자사 매장 리뷰 수집 용도로만 사용하세요.

## 출력물

`output/` 폴더에 날짜별로 저장됩니다:
- `reviews_raw_YYYYMMDD.json`      ← 수집 원본
- `reviews_analyzed_YYYYMMDD.json` ← 분석 결과
- `stats_YYYYMMDD.json`            ← 집계 통계
- `report_YYYYMMDD.html`           ← 보고서 HTML
- `report_YYYYMMDD.png`            ← 보고서 이미지 (이메일 첨부)
