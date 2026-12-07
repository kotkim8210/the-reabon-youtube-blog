"""이벤트 당첨자: 타이벡감귤은 제이비티 양식으로 발주 (2026-12-07)."""

from io import BytesIO

from openpyxl import load_workbook

from app.processors import event_order


def _csv(rows: list[list[str]]) -> bytes:
    header = "경품명,별명,개인 식별 정보 확인,이름,연락처,주소,주문 아이디,구매 금액,환불/취소 금액,환불/날짜/시간"
    return "\n".join([header] + [",".join(r) for r in rows]).encode("utf-8-sig")


def _row(prize: str, name: str, order_id: str = "3102630001234") -> list[str]:
    return [prize, "닉", "Y", name, "010-2221-9527", "서울특별시 송파구 문정동 136", order_id, "14800", "0", ""]


def test_tyvek_prize_routed_to_jbt():
    assert event_order.event_supplier("타이벡감귤 5kg") == "jbt"
    assert event_order.event_product_name("타이벡감귤 5kg") == "타이벡감귤(중대과)5kg(2L~3L)"
    assert event_order.event_product_name("타이벡 감귤 꼬마과 (2kg)") == "타이벡감귤(꼬마과)2kg(3S~2S)"
    assert event_order.event_product_name("타이벡감귤 로얄과 3kg") == "타이벡감귤(로얄과)3kg(2S~S)"
    # 등급·kg를 못 읽어도 제주다팜으로 새지 않는다(경품명 원문으로 제이비티)
    assert event_order.event_supplier("타이벡감귤 2kg") == "jbt"
    assert event_order.event_product_name("타이벡감귤 2kg") == "타이벡감귤 2kg"
    # 황금향(상품명에 '감귤')은 그대로 제주다팜
    assert event_order.event_supplier("노지 황금향 감귤 2kg") == "jejudapam"


def test_process_tyvek_jbt_workbook():
    results = event_order.process(_csv([_row("타이벡감귤 로얄과 5kg", "오윤영")]))
    assert len(results) == 1
    output, filename, stats = results[0]
    assert stats["supplier"] == "제이비티"
    assert "제이비티" in filename and "타이벡감귤" in filename and "청사과" not in filename
    assert "타이벡감귤" in stats["product"]
    ws = load_workbook(BytesIO(output)).active
    assert ws.cell(1, 5).value == "품목명"
    assert ws.cell(2, 2).value == "오윤영"
    assert ws.cell(2, 5).value == "타이벡감귤(로얄과)5kg(2S~S)"
    assert ws.cell(2, 10).value == "3102630001234"
    assert "needs_check" not in stats


def test_apple_and_tyvek_share_one_jbt_file():
    results = event_order.process(_csv([
        _row("아오리사과  소과 (2kg)", "가나다"),
        _row("타이벡감귤 3kg", "라마바", order_id="3102630005678"),
        _row("미니밤호박1kg", "순유선", order_id="12102324980320"),
    ]))
    by_supplier = {st["supplier"]: (b, f, st) for b, f, st in results}
    assert set(by_supplier) == {"제이비티", "제주다팜"}
    output, filename, stats = by_supplier["제이비티"]
    assert stats["winners"] == 2
    assert "청사과_타이벡감귤" in filename
    ws = load_workbook(BytesIO(output)).active
    names = {ws.cell(r, 2).value: ws.cell(r, 5).value for r in range(2, ws.max_row + 1)}
    assert names == {
        "가나다": "청사과가정용A급(소과)2kg(11-15과)",
        "라마바": "타이벡감귤(중대과)3kg(2L~3L)",
    }


def test_unreadable_tyvek_prize_flagged():
    results = event_order.process(_csv([_row("타이벡감귤 2kg", "오윤영")]))
    _output, _filename, stats = results[0]
    assert stats["supplier"] == "제이비티"
    assert "타이벡감귤 경품 1건" in stats["needs_check"]
