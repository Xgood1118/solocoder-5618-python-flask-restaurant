from . import (store, Order, OrderItem, OrderStatus, TableStatus,
               generate_id, now)
from typing import List, Optional, Dict


def list_orders(table_id: Optional[str] = None, status: Optional[str] = None) -> List[Dict]:
    result = []
    for o in store.orders.values():
        if table_id and o.table_id != table_id:
            continue
        if status and o.status.value != status:
            continue
        result.append(o.to_dict())
    result.sort(key=lambda x: x["created_at"], reverse=True)
    return result


def get_order(order_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    return o.to_dict() if o else None


def get_orders_by_table(table_id: str, exclude_completed: bool = False) -> List[Dict]:
    result = []
    for o in store.orders.values():
        if o.table_id != table_id:
            continue
        if exclude_completed and o.status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]:
            continue
        result.append(o.to_dict())
    result.sort(key=lambda x: x["created_at"])
    return result


def create_order(table_id: str, waiter: str = "") -> Dict:
    t = store.tables.get(table_id)
    if not t:
        raise ValueError("桌位不存在")
    oid = generate_id()
    order = Order(
        id=oid, table_id=table_id,
        table_number=t.number, waiter=waiter
    )
    store.orders[oid] = order
    return order.to_dict()


def add_item(order_id: str, menu_item_id: str, quantity: int = 1, notes: str = "") -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    if o.status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]:
        return None
    m = store.menu_items.get(menu_item_id)
    if not m:
        return None
    if m.is_sold_out:
        raise ValueError(f"{m.name} 已售罄")
    iid = generate_id()
    item = OrderItem(
        id=iid, menu_item_id=menu_item_id, name=m.name,
        price_fen=m.price_fen, quantity=quantity, notes=notes
    )
    o.items.append(item)
    return o.to_dict()


def update_item_quantity(order_id: str, item_id: str, quantity: int) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    for item in o.items:
        if item.id == item_id:
            if quantity <= 0:
                o.items.remove(item)
            else:
                item.quantity = quantity
            break
    return o.to_dict()


def remove_item(order_id: str, item_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    o.items = [item for item in o.items if item.id != item_id]
    return o.to_dict()


def update_item_notes(order_id: str, item_id: str, notes: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    for item in o.items:
        if item.id == item_id:
            item.notes = notes
            break
    return o.to_dict()


def place_order(order_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    if not o.items:
        raise ValueError("订单为空，无法下单")
    o.status = OrderStatus.PLACED
    o.placed_at = now()
    t = store.tables.get(o.table_id)
    if t and t.status == TableStatus.IDLE:
        t.status = TableStatus.OCCUPIED
    return o.to_dict()


def mark_item_served(order_id: str, item_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    for item in o.items:
        if item.id == item_id:
            item.status = "已上菜"
            break
    all_served = all(item.status == "已上菜" for item in o.items)
    if all_served and o.status == OrderStatus.PLACED:
        o.status = OrderStatus.SERVED
    return o.to_dict()


def mark_all_served(order_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    for item in o.items:
        item.status = "已上菜"
    o.status = OrderStatus.SERVED
    return o.to_dict()


def refund_item(order_id: str, item_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    for item in o.items:
        if item.id == item_id and item.status == "已上菜":
            item.status = "已退菜"
            break
    return o.to_dict()


def cancel_order(order_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    if o.status in [OrderStatus.SERVED, OrderStatus.COMPLETED]:
        return None
    o.status = OrderStatus.CANCELLED
    return o.to_dict()


def complete_order(order_id: str) -> Optional[Dict]:
    o = store.orders.get(order_id)
    if not o:
        return None
    o.status = OrderStatus.COMPLETED
    o.completed_at = now()
    return o.to_dict()
