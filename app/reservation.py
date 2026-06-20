from . import (store, Reservation, ReservationStatus, TableStatus,
               generate_id, now)
from datetime import datetime, timedelta
from typing import List, Optional, Dict
import logging

logger = logging.getLogger(__name__)


def _parse_time(time_str: str) -> datetime:
    for fmt in ["%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"]:
        try:
            return datetime.strptime(time_str, fmt)
        except ValueError:
            continue
    return datetime.fromisoformat(time_str)


def _is_time_conflict(table_id: str, start: datetime, end: datetime, exclude_id: Optional[str] = None) -> bool:
    for r in store.reservations.values():
        if r.id == exclude_id:
            continue
        if r.table_id != table_id:
            continue
        if r.status in [ReservationStatus.CANCELLED, ReservationStatus.EXPIRED]:
            continue
        r_start = r.arrival_time
        r_end = r.end_time
        if start < r_end and end > r_start:
            return True
    return False


def find_suitable_table(guest_count: int, arrival_time: datetime, duration: int = 90) -> Optional[str]:
    end_time = arrival_time + timedelta(minutes=duration)
    candidates = []
    for t in store.tables.values():
        if not t.is_available:
            continue
        if t.capacity < guest_count:
            continue
        if t.capacity > guest_count * 2 and guest_count >= 4:
            continue
        if _is_time_conflict(t.id, arrival_time, end_time):
            continue
        candidates.append((t, t.capacity - guest_count))
    if not candidates:
        return None
    candidates.sort(key=lambda x: (x[1], x[0].number))
    return candidates[0][0].id


def list_reservations(status: Optional[str] = None, date: Optional[str] = None) -> List[Dict]:
    result = []
    for r in store.reservations.values():
        if status and r.status.value != status:
            continue
        if date:
            if r.arrival_time.strftime("%Y-%m-%d") != date:
                continue
        result.append(r.to_dict())
    result.sort(key=lambda x: x["arrival_time"], reverse=True)
    return result


def get_reservation(reservation_id: str) -> Optional[Dict]:
    r = store.reservations.get(reservation_id)
    return r.to_dict() if r else None


def create_reservation(guest_name: str, phone: str, guest_count: int,
                       arrival_time: str, duration_minutes: int = 90,
                       notes: str = "", table_id: Optional[str] = None) -> Dict:
    arrival = _parse_time(arrival_time)
    if not table_id:
        table_id = find_suitable_table(guest_count, arrival, duration_minutes)
    if not table_id:
        raise ValueError("没有可用的桌位")
    end_time = arrival + timedelta(minutes=duration_minutes)
    if _is_time_conflict(table_id, arrival, end_time):
        raise ValueError("该桌位此时段已被预订")

    rid = generate_id()
    reservation = Reservation(
        id=rid, guest_name=guest_name, phone=phone, guest_count=guest_count,
        arrival_time=arrival, duration_minutes=duration_minutes,
        table_id=table_id, notes=notes, status=ReservationStatus.CONFIRMED
    )
    store.reservations[rid] = reservation
    _send_sms(phone, f"【餐厅预订】{guest_name}您好，您的{arrival.strftime('%m月%d日%H:%M')}订位已确认，桌号：{store.tables[table_id].number}号")
    return reservation.to_dict()


def update_reservation(reservation_id: str, **kwargs) -> Optional[Dict]:
    r = store.reservations.get(reservation_id)
    if not r:
        return None
    if "guest_name" in kwargs:
        r.guest_name = kwargs["guest_name"]
    if "phone" in kwargs:
        r.phone = kwargs["phone"]
    if "guest_count" in kwargs:
        r.guest_count = kwargs["guest_count"]
    if "arrival_time" in kwargs:
        r.arrival_time = _parse_time(kwargs["arrival_time"])
    if "duration_minutes" in kwargs:
        r.duration_minutes = kwargs["duration_minutes"]
    if "notes" in kwargs:
        r.notes = kwargs["notes"]
    if "status" in kwargs:
        r.status = ReservationStatus(kwargs["status"])
    if "table_id" in kwargs:
        r.table_id = kwargs["table_id"]
    return r.to_dict()


def cancel_reservation(reservation_id: str) -> Optional[Dict]:
    return update_reservation(reservation_id, status=ReservationStatus.CANCELLED.value)


def confirm_arrival(reservation_id: str) -> Optional[Dict]:
    r = store.reservations.get(reservation_id)
    if not r:
        return None
    r.status = ReservationStatus.ARRIVED
    if r.table_id:
        t = store.tables.get(r.table_id)
        if t:
            t.status = TableStatus.OCCUPIED
    return r.to_dict()


def check_and_send_reminders():
    current = now()
    for r in store.reservations.values():
        if r.reminder_sent:
            continue
        if r.status not in [ReservationStatus.CONFIRMED, ReservationStatus.PENDING]:
            continue
        diff = (r.arrival_time - current).total_seconds() / 60
        if 55 <= diff <= 65:
            _send_sms(r.phone, f"【餐厅提醒】{r.guest_name}您好，您的订位将在{r.arrival_time.strftime('%H:%M')}开始，请准时到店。")
            r.reminder_sent = True


def _send_sms(phone: str, message: str):
    logger.info(f"[SMS Mock] 发送给 {phone}: {message}")
    print(f"[SMS Mock] 发送给 {phone}: {message}")
