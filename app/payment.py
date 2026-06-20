from . import (store, Payment, PaymentMethod, OrderStatus, TableStatus,
               generate_id, now, fen_to_yuan)
from typing import List, Optional, Dict
from datetime import datetime


def list_payments(date_from: Optional[str] = None, date_to: Optional[str] = None) -> List[Dict]:
    result = []
    for p in store.payments.values():
        if date_from:
            df = datetime.strptime(date_from, "%Y-%m-%d")
            if p.created_at.date() < df.date():
                continue
        if date_to:
            dt = datetime.strptime(date_to, "%Y-%m-%d")
            if p.created_at.date() > dt.date():
                continue
        result.append(p.to_dict())
    result.sort(key=lambda x: x["created_at"], reverse=True)
    return result


def get_payment(payment_id: str) -> Optional[Dict]:
    p = store.payments.get(payment_id)
    return p.to_dict() if p else None


def calculate_total(order_ids: List[str]) -> Dict:
    total = 0
    for oid in order_ids:
        o = store.orders.get(oid)
        if o:
            total += o.total_fen
    return {"total_fen": total, "total_yuan": fen_to_yuan(total)}


def apply_discount(total_fen: int, discount_type: str, discount_value: float = 0) -> Dict:
    discount = 0
    if discount_type == "full_reduction":
        thresholds = [(10000, 1000), (20000, 2500), (30000, 5000)]
        for threshold, reduction in reversed(thresholds):
            if total_fen >= threshold:
                discount = reduction
                break
    elif discount_type == "discount":
        rate = discount_value if 0 < discount_value <= 1 else 0.9
        discount = int(total_fen * (1 - rate))
    elif discount_type == "round_off":
        discount = total_fen % 100
    elif discount_type == "coupon":
        discount = int(discount_value * 100) if discount_value > 0 else 0
    discount = min(discount, total_fen)
    final = total_fen - discount
    return {
        "total_fen": total_fen,
        "discount_fen": discount,
        "final_fen": final,
        "total_yuan": fen_to_yuan(total_fen),
        "discount_yuan": fen_to_yuan(discount),
        "final_yuan": fen_to_yuan(final)
    }


def create_payment(order_ids: List[str], method: str,
                   discount_type: str = "", discount_value: float = 0) -> Dict:
    calc = calculate_total(order_ids)
    disc = apply_discount(calc["total_fen"], discount_type, discount_value)
    pid = generate_id()
    payment = Payment(
        id=pid, order_ids=order_ids, total_fen=disc["total_fen"],
        discount_fen=disc["discount_fen"], final_fen=disc["final_fen"],
        method=PaymentMethod(method), discount_type=discount_type
    )
    store.payments[pid] = payment
    for oid in order_ids:
        o = store.orders.get(oid)
        if o:
            o.status = OrderStatus.COMPLETED
            o.completed_at = now()
            t = store.tables.get(o.table_id)
            if t:
                table_orders = [oo for oo in store.orders.values()
                                if oo.table_id == o.table_id
                                and oo.status not in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]]
                if not table_orders:
                    t.status = TableStatus.CLEANING
    return payment.to_dict()


def split_bill_aa(order_ids: List[str], person_count: int) -> List[Dict]:
    calc = calculate_total(order_ids)
    per_person = calc["total_fen"] // person_count
    remainder = calc["total_fen"] - per_person * person_count
    result = []
    for i in range(person_count):
        share = per_person + (1 if i < remainder else 0)
        result.append({
            "person": i + 1,
            "share_fen": share,
            "share_yuan": fen_to_yuan(share)
        })
    return result


def split_bill_by_order(order_ids: List[str]) -> List[Dict]:
    result = []
    for oid in order_ids:
        o = store.orders.get(oid)
        if o:
            result.append({
                "order_id": oid,
                "table_number": o.table_number,
                "amount_fen": o.total_fen,
                "amount_yuan": fen_to_yuan(o.total_fen)
            })
    return result


def generate_receipt(payment_id: str) -> str:
    p = store.payments.get(payment_id)
    if not p:
        return ""
    lines = []
    lines.append("=" * 40)
    lines.append("        小餐厅小票")
    lines.append("=" * 40)
    lines.append(f"单号: {p.id}")
    lines.append(f"时间: {p.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("-" * 40)
    for oid in p.order_ids:
        o = store.orders.get(oid)
        if o:
            lines.append(f"桌号: {o.table_number}")
            for item in o.items:
                if item.status == "已退菜":
                    continue
                price = fen_to_yuan(item.price_fen)
                subtotal = fen_to_yuan(item.subtotal_fen)
                lines.append(f"{item.name:<16} {price}x{item.quantity:>2} = {subtotal}")
                if item.notes:
                    lines.append(f"  备注: {item.notes}")
    lines.append("-" * 40)
    lines.append(f"合计: {fen_to_yuan(p.total_fen)} 元")
    if p.discount_fen > 0:
        lines.append(f"优惠: -{fen_to_yuan(p.discount_fen)} 元")
    lines.append(f"实付: {fen_to_yuan(p.final_fen)} 元")
    lines.append(f"支付方式: {p.method.value}")
    lines.append("=" * 40)
    lines.append("      谢谢光临，欢迎下次再来！")
    lines.append("=" * 40)
    return "\n".join(lines)


def mark_receipt_printed(payment_id: str) -> Optional[Dict]:
    p = store.payments.get(payment_id)
    if not p:
        return None
    p.receipt_printed = True
    return p.to_dict()
