"""종목 마스터 내보내기 → data/export/stock.csv (다른 레포가 DB 없이 종목 목록을 읽게)

python -m src.s15_export_stocks

종목 마스터 = KOSPI200 + KOSDAQ150 + lattae-alert 감시 종목(s01 --alert).
lattae-api(종목 검색), lattae-app, lattae-alert(감시 종목)가 이 파일을 원천으로 쓴다.
- aliases: stock_alias 전체('|'로 연결, 정렬). 위험한 alias 판단은 s07 리포트를 따른다
- business_tags: 사업 태그(product · application · customer · raw_material · exposure) 수. 0이면 태그를 아직 안 만든 종목
종목코드 순으로 쓴다 (다시 실행해도 같은 파일이 나오도록 시각 값은 넣지 않는다).
"""
from __future__ import annotations

import csv

from .common import DATA, db

OUT = DATA / "export" / "stock.csv"
QUERY = """
SELECT s.stock_code, COALESCE(s.stock_name, s.name) AS stock_name, s.name, s.market, s.index_name, s.alert_monitored,
       COALESCE((SELECT string_agg(a.alias, '|' ORDER BY a.alias) FROM stock_alias a WHERE a.stock_code = s.stock_code), '') AS aliases,
       (SELECT count(*) FROM stock_tag st JOIN tag t USING (tag_id)
         WHERE st.stock_code = s.stock_code
           AND t.axis IN ('product', 'application', 'customer', 'raw_material', 'exposure')) AS business_tags
FROM stock s
WHERE s.index_name IS NOT NULL OR s.alert_monitored
ORDER BY s.stock_code
"""


def main():
    OUT.parent.mkdir(exist_ok=True)
    with db() as conn, conn.cursor() as cur:
        cur.execute(QUERY)
        cols = [d.name for d in cur.description]
        rows = cur.fetchall()
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:  # 엑셀에서 한글 깨짐 방지
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    untagged = sum(1 for r in rows if r[-1] == 0)
    print(f"{len(rows)}종목 (사업 태그 없음 {untagged}) → {OUT}")


if __name__ == "__main__":
    main()
