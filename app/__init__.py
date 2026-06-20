from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum
import uuid
import json
import os


class TableStatus(str, Enum):
    IDLE = "空闲"
    RESERVED = "已预订"
    OCCUPIED = "用餐中"
    CLEANING = "清洁中"
    MAINTENANCE = "维修中"


class TableLocation(str, Enum):
    HALL = "大厅"
    ROOM = "包间"
    WINDOW = "窗边"


class ReservationStatus(str, Enum):
    PENDING = "待确认"
    CONFIRMED = "已确认"
    ARRIVED = "已到店"
    CANCELLED = "已取消"
    EXPIRED = "已过期"


class QueueStatus(str, Enum):
    WAITING = "等待中"
    CALLED = "已叫号"
    SERVED = "已就座"
    SKIPPED = "已跳过"
    MISSED = "已过号"
    CANCELLED = "已取消"


class OrderStatus(str, Enum):
    PENDING = "待下单"
    PLACED = "已下单"
    SERVED = "已上菜"
    COMPLETED = "已完成"
    CANCELLED = "已取消"


class PaymentMethod(str, Enum):
    CASH = "现金"
    WECHAT = "微信"
    ALIPAY = "支付宝"
    CARD = "刷卡"


class SpicyLevel(str, Enum):
    NONE = "不辣"
    MILD = "微辣"
    MEDIUM = "中辣"
    HOT = "辣"
    VERY_HOT = "特辣"


def generate_id() -> str:
    return uuid.uuid4().hex[:12]


def now() -> datetime:
    return datetime.now()


def price_to_fen(yuan: float) -> int:
    return int(round(yuan * 100))


def fen_to_yuan(fen: int) -> str:
    return f"{fen / 100:.2f}"


@dataclass
class Table:
    id: str
    number: str
    capacity: int
    location: TableLocation
    status: TableStatus = TableStatus.IDLE
    is_available: bool = True

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "number": self.number,
            "capacity": self.capacity,
            "location": self.location.value,
            "status": self.status.value,
            "is_available": self.is_available
        }


@dataclass
class Reservation:
    id: str
    guest_name: str
    phone: str
    guest_count: int
    arrival_time: datetime
    duration_minutes: int = 90
    table_id: Optional[str] = None
    status: ReservationStatus = ReservationStatus.PENDING
    notes: str = ""
    created_at: datetime = field(default_factory=now)
    reminder_sent: bool = False

    @property
    def end_time(self) -> datetime:
        from datetime import timedelta
        return self.arrival_time + timedelta(minutes=self.duration_minutes)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "guest_name": self.guest_name,
            "phone": self.phone,
            "guest_count": self.guest_count,
            "arrival_time": self.arrival_time.strftime("%Y-%m-%d %H:%M"),
            "duration_minutes": self.duration_minutes,
            "table_id": self.table_id,
            "status": self.status.value,
            "notes": self.notes,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
            "reminder_sent": self.reminder_sent
        }


@dataclass
class QueueItem:
    id: str
    number: int
    guest_name: str
    phone: str
    guest_count: int
    status: QueueStatus = QueueStatus.WAITING
    created_at: datetime = field(default_factory=now)
    table_id: Optional[str] = None

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "number": self.number,
            "guest_name": self.guest_name,
            "phone": self.phone,
            "guest_count": self.guest_count,
            "status": self.status.value,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
            "table_id": self.table_id
        }


@dataclass
class MenuCategory:
    id: str
    name: str
    sort_order: int = 0

    def to_dict(self) -> Dict:
        return {"id": self.id, "name": self.name, "sort_order": self.sort_order}


@dataclass
class MenuItem:
    id: str
    name: str
    price_fen: int
    category_id: str
    image: str = ""
    description: str = ""
    spicy_level: SpicyLevel = SpicyLevel.NONE
    tags: List[str] = field(default_factory=list)
    is_signature: bool = False
    is_sold_out: bool = False

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "price_fen": self.price_fen,
            "price_yuan": fen_to_yuan(self.price_fen),
            "category_id": self.category_id,
            "image": self.image,
            "description": self.description,
            "spicy_level": self.spicy_level.value,
            "tags": self.tags,
            "is_signature": self.is_signature,
            "is_sold_out": self.is_sold_out
        }


@dataclass
class Combo:
    id: str
    name: str
    price_fen: int
    items: List[Dict] = field(default_factory=list)
    description: str = ""
    is_sold_out: bool = False

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "price_fen": self.price_fen,
            "price_yuan": fen_to_yuan(self.price_fen),
            "items": self.items,
            "description": self.description,
            "is_sold_out": self.is_sold_out
        }


@dataclass
class OrderItem:
    id: str
    menu_item_id: str
    name: str
    price_fen: int
    quantity: int
    notes: str = ""
    status: str = "待上菜"
    is_combo: bool = False

    @property
    def subtotal_fen(self) -> int:
        return self.price_fen * self.quantity

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "menu_item_id": self.menu_item_id,
            "name": self.name,
            "price_fen": self.price_fen,
            "price_yuan": fen_to_yuan(self.price_fen),
            "quantity": self.quantity,
            "notes": self.notes,
            "status": self.status,
            "is_combo": self.is_combo,
            "subtotal_fen": self.subtotal_fen,
            "subtotal_yuan": fen_to_yuan(self.subtotal_fen)
        }


@dataclass
class Order:
    id: str
    table_id: str
    table_number: str
    items: List[OrderItem] = field(default_factory=list)
    status: OrderStatus = OrderStatus.PENDING
    waiter: str = ""
    created_at: datetime = field(default_factory=now)
    placed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    @property
    def total_fen(self) -> int:
        return sum(item.subtotal_fen for item in self.items)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "table_id": self.table_id,
            "table_number": self.table_number,
            "order_items": [item.to_dict() for item in self.items],
            "status": self.status.value,
            "waiter": self.waiter,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
            "placed_at": self.placed_at.strftime("%Y-%m-%d %H:%M") if self.placed_at else None,
            "completed_at": self.completed_at.strftime("%Y-%m-%d %H:%M") if self.completed_at else None,
            "total_fen": self.total_fen,
            "total_yuan": fen_to_yuan(self.total_fen)
        }


@dataclass
class Payment:
    id: str
    order_ids: List[str]
    total_fen: int
    discount_fen: int
    final_fen: int
    method: PaymentMethod
    discount_type: str = ""
    created_at: datetime = field(default_factory=now)
    receipt_printed: bool = False

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "order_ids": self.order_ids,
            "total_fen": self.total_fen,
            "total_yuan": fen_to_yuan(self.total_fen),
            "discount_fen": self.discount_fen,
            "discount_yuan": fen_to_yuan(self.discount_fen),
            "final_fen": self.final_fen,
            "final_yuan": fen_to_yuan(self.final_fen),
            "method": self.method.value,
            "discount_type": self.discount_type,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
            "receipt_printed": self.receipt_printed
        }


class Store:
    def __init__(self):
        self.tables: Dict[str, Table] = {}
        self.reservations: Dict[str, Reservation] = {}
        self.queue: Dict[str, QueueItem] = {}
        self.queue_counter: int = 0
        self.menu_categories: Dict[str, MenuCategory] = {}
        self.menu_items: Dict[str, MenuItem] = {}
        self.combos: Dict[str, Combo] = {}
        self.orders: Dict[str, Order] = {}
        self.payments: Dict[str, Payment] = {}
        self.avg_meal_minutes: int = 60
        self._init_sample_data()

    def _init_sample_data(self):
        locations = [TableLocation.HALL, TableLocation.HALL, TableLocation.WINDOW,
                     TableLocation.HALL, TableLocation.HALL, TableLocation.WINDOW,
                     TableLocation.ROOM, TableLocation.HALL, TableLocation.HALL, TableLocation.ROOM]
        capacities = [2, 4, 4, 6, 2, 4, 10, 8, 4, 6]
        for i in range(10):
            tid = generate_id()
            self.tables[tid] = Table(
                id=tid,
                number=f"{i + 1:02d}",
                capacity=capacities[i],
                location=locations[i]
            )

        cats = [("凉菜", 1), ("热菜", 2), ("主食", 3), ("汤", 4), ("饮品", 5), ("酒水", 6)]
        cat_ids = {}
        for name, order in cats:
            cid = generate_id()
            cat_ids[name] = cid
            self.menu_categories[cid] = MenuCategory(id=cid, name=name, sort_order=order)

        dishes = [
            ("凉拌黄瓜", 18, "凉菜", SpicyLevel.MILD, ["清爽"], True, False, "清脆爽口"),
            ("口水鸡", 38, "凉菜", SpicyLevel.HOT, ["招牌"], True, False, "麻辣鲜香"),
            ("宫保鸡丁", 48, "热菜", SpicyLevel.MEDIUM, ["经典"], True, False, "酸甜微辣"),
            ("鱼香肉丝", 42, "热菜", SpicyLevel.MEDIUM, ["经典"], False, False, "川菜经典"),
            ("水煮牛肉", 68, "热菜", SpicyLevel.VERY_HOT, ["辣"], True, False, "麻辣嫩滑"),
            ("清炒时蔬", 28, "热菜", SpicyLevel.NONE, ["清淡"], False, False, "时令蔬菜"),
            ("米饭", 3, "主食", SpicyLevel.NONE, [], False, False, "东北大米"),
            ("牛肉面", 28, "主食", SpicyLevel.MILD, [], False, False, "红烧牛肉"),
            ("番茄鸡蛋汤", 18, "汤", SpicyLevel.NONE, ["家常"], False, False, "营养美味"),
            ("酸辣汤", 22, "汤", SpicyLevel.MEDIUM, [], False, False, "开胃暖身"),
            ("可乐", 8, "饮品", SpicyLevel.NONE, ["冷饮"], False, False, "冰镇可乐"),
            ("鲜榨橙汁", 18, "饮品", SpicyLevel.NONE, ["鲜榨"], False, False, "100%橙汁"),
            ("青岛啤酒", 12, "酒水", SpicyLevel.NONE, [], False, False, "500ml"),
            ("二锅头", 38, "酒水", SpicyLevel.NONE, ["白酒"], False, False, "56度"),
        ]
        for name, price, cat, spicy, tags, sig, sold, desc in dishes:
            mid = generate_id()
            self.menu_items[mid] = MenuItem(
                id=mid, name=name, price_fen=price_to_fen(price),
                category_id=cat_ids[cat], spicy_level=spicy, tags=tags,
                is_signature=sig, is_sold_out=sold, description=desc
            )


store = Store()
