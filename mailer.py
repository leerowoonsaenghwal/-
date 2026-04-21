"""
보고서 이메일 발송 (Gmail SMTP)
Gmail 앱 비밀번호 사용: https://myaccount.google.com/apppasswords
"""
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from datetime import date
from config import SMTP_EMAIL, SMTP_PASSWORD, REPORT_TO


def send_report_email(image_path: str, stats: dict) -> bool:
    today     = date.today().strftime("%Y년 %m월 %d일")
    total     = stats["total"]
    pos_rate  = round(stats["positive"] / total * 100) if total else 0
    neg_rate  = round(stats["negative"] / total * 100) if total else 0

    msg = MIMEMultipart()
    msg["From"]    = SMTP_EMAIL
    msg["To"]      = REPORT_TO
    msg["Subject"] = f"[카페 공명] 일일 리뷰 보고서 · {today}"

    body = f"""안녕하세요,

오늘의 카페 공명 전체 매장 리뷰 분석 결과입니다.

📊 요약
- 총 수집 리뷰: {total:,}건
- 긍정 비율: {pos_rate}%
- 부정 비율: {neg_rate}%
- 평균 평점: {stats.get('avg_rating') or '-'} / 5.0

상세 내용은 첨부된 이미지를 확인해주세요.

---
본 메일은 자동으로 발송됩니다.
"""
    msg.attach(MIMEText(body, "plain", "utf-8"))

    # 이미지 첨부
    with open(image_path, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
    encoders.encode_base64(part)
    filename = f"review_report_{date.today().strftime('%Y%m%d')}.png"
    part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
    msg.attach(part)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.sendmail(SMTP_EMAIL, REPORT_TO, msg.as_string())
        print(f"[Email] 발송 완료 → {REPORT_TO}")
        return True
    except Exception as e:
        print(f"[Email] 발송 실패: {e}")
        return False
