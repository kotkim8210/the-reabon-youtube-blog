"""타이벡감귤 제이비티 발주·운송장 (2026-11-30)."""

from io import BytesIO

from openpyxl import Workbook, load_workbook

from app.processors import tomato_order
from app.processors.tomato_tracking import is_jbt_tracking_target, product_type_for

COUPANG = "제주 타이벡 감귤 노지 귤 중대과"


def test_option_name_for_allowed_kgs():
    f = tomato_order.jbt_tyvek_option
    assert f(COUPANG, "1박스 5kg") == "타이벡감귤(중대과)5kg(2L~3L)"
    assert f(COUPANG, "1박스 3kg") == "타이벡감귤(중대과)3kg(2L~3L)"
    assert f(COUPANG, "1박스 10kg") == "타이벡감귤(중대과)10kg(2L~3L)"
    # 취급하지 않는 kg은 발주하지 않는다
    assert f(COUPANG, "1박스 2kg") is None


def test_excludes_non_gamgyul_tyvek_and_citrus():
    f = tomato_order.is_jbt_tyvek_order
    assert f("타이벡 매트리스 커버", "1개") is False
    assert f("타이벡 감귤 주스", "1박스 5kg") is False
    assert f("제주 타이벡 한라봉", "1박스 5kg") is False
    assert f("제주 노지 황금향 제철 감귤", "1박스 5kg") is False
    assert f(COUPANG, "1박스 5kg") is True


def _delivery(rows: list[dict]) -> bytes:
    wb = Workbook()
    ws = wb.active
    for i, r in enumerate(rows):
        row = i + 2
        ws.cell(row, 3, r.get("order_no", f"OID{i}"))
        ws.cell(row, 11, r["product"])
        ws.cell(row, 12, r["option"])
        ws.cell(row, 23, r.get("qty", 1))
        ws.cell(row, 27, r.get("name", f"수취인{i}"))
        ws.cell(row, 28, "010-8244-8709")
        ws.cell(row, 29, "12345")
        ws.cell(row, 30, "부산 사상구 사상로 342번길 21")
        ws.cell(row, 31, "문 앞")
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_tyvek_goes_to_jbt_order_sheet():
    data = _delivery([
        {"product": COUPANG, "option": "1박스 5kg", "name": "홍지영", "qty": 2},
        {"product": "콜라비 정품", "option": "3kg", "name": "제외대상"},
    ])
    results = tomato_order.process_outputs(data)
    assert results, "제이비티 발주서가 나와야 한다"
    out, filename, _stats = results[0]
    assert filename.startswith("제이비_") and "타이벡감귤" in filename
    ws = load_workbook(BytesIO(out)).active
    # 합배송 불가 규칙 — 수량 2면 수량1 두 행
    rows = [(ws.cell(r, 2).value, ws.cell(r, 5).value, ws.cell(r, 6).value) for r in range(2, ws.max_row + 1)]
    assert rows == [
        ("홍지영", "타이벡감귤(중대과)5kg(2L~3L)", "1"),
        ("홍지영", "타이벡감귤(중대과)5kg(2L~3L)", "1"),
    ]


def test_tracking_target():
    assert product_type_for(COUPANG) == "타이벡감귤"
    assert is_jbt_tracking_target(COUPANG, "1박스 5kg") is True
    assert is_jbt_tracking_target(COUPANG, "1박스 2kg") is False
