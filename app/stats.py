from . import store, OrderStatus, TableStatus, fen_to_yuan
from typing import Dict, List
from datetime import datetime, timedelta


def today_stats() -> Dict:
    today = datetime.now().date()
    total_revenue = 0
    order_count = 0
    dish_sales: Dict[str, Dict] = {}
    table_usage: Dict[str, int] = {}

    for p in store.payments.values():
        if p.created_at.date() == today:
            total_revenue += p.final_fen

    for o in store.orders.values():
        if o.created_at.date() == today and o.status != OrderStatus.CANCELLED:
            order_count += 1
            table_usage[o.table_id] = table_usage.get(o.table_id, 0) + 1
            for item in o.items:
                if item.status == "已退菜":
                    continue
                if item.menu_item_id not in dish_sales:
                    dish_sales[item.menu_item_id] = {
                        "name": item.name,
                        "quantity": 0,
                        "revenue_fen": 0
                    }
                dish_sales[item.menu_item_id]["quantity"] += item.quantity
                dish_sales[item.menu_item_id]["revenue_fen"] += item.subtotal_fen

    total_capacity = sum(t.capacity for t in store.tables.values())
    used_capacity = sum(t.capacity for t in store.tables.values()
                        if t.status in [TableStatus.OCCUPIED, TableStatus.RESERVED])
    occupancy_rate = (used_capacity / total_capacity * 100) if total_capacity > 0 else 0

    top_dishes = sorted(dish_sales.values(), key=lambda x: x["quantity"], reverse=True)[:10]
    for d in top_dishes:
        d["revenue_yuan"] = fen_to_yuan(d["revenue_fen"])

    return {
        "date": today.strftime("%Y-%m-%d"),
        "total_revenue_fen": total_revenue,
        "total_revenue_yuan": fen_to_yuan(total_revenue),
        "order_count": order_count,
        "occupancy_rate": round(occupancy_rate, 1),
        "top_dishes": top_dishes,
        "active_table_count": sum(1 for t in store.tables.values()
                                  if t.status == TableStatus.OCCUPIED),
        "total_table_count": len(store.tables)
    }


def history_orders(date_from: str = None, date_to: str = None,
                   table_id: str = None, waiter: str = None,
                   min_amount: float = None, max_amount: float = None) -> List[Dict]:
    result = []
    for o in store.orders.values():
        if o.status == OrderStatus.CANCELLED:
            continue
        if date_from:
            df = datetime.strptime(date_from, "%Y-%m-%d").date()
            if o.created_at.date() < df:
                continue
        if date_to:
            dt = datetime.strptime(date_to, "%Y-%m-%d").date()
            if o.created_at.date() > dt:
                continue
        if table_id and o.table_id != table_id:
            continue
        if waiter and waiter not in o.waiter:
            continue
        if min_amount is not None and o.total_fen < int(min_amount * 100):
            continue
        if max_amount is not None and o.total_fen > int(max_amount * 100):
            continue
        result.append(o.to_dict())
    result.sort(key=lambda x: x["created_at"], reverse=True)
    return result


def dashboard() -> Dict:
    ts = today_stats()
    queue_info = {}
    try:
        from . import queue as queue_mod
        queue_info = queue_mod.get_queue_info()
    except Exception:
        pass
    return {
        "today": ts,
        "queue": queue_info,
        "tables": {
            "total": len(store.tables),
            "idle": sum(1 for t in store.tables.values() if t.status == TableStatus.IDLE),
            "occupied": sum(1 for t in store.tables.values() if t.status == TableStatus.OCCUPIED),
            "reserved": sum(1 for t in store.tables.values() if t.status == TableStatus.RESERVED),
            "cleaning": sum(1 for t in store.tables.values() if t.status == TableStatus.CLEANING),
            "maintenance": sum(1 for t in store.tables.values() if t.status == TableStatus.MAINTENANCE),
        }
    }
