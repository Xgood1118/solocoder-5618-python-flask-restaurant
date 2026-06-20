from . import (store, QueueItem, QueueStatus, TableStatus,
               generate_id, now)
from typing import List, Optional, Dict


def get_queue_info() -> Dict:
    waiting = [q for q in store.queue.values() if q.status == QueueStatus.WAITING]
    called = [q for q in store.queue.values() if q.status == QueueStatus.CALLED]
    current_called = called[-1] if called else None
    return {
        "current_number": current_called.number if current_called else 0,
        "waiting_count": len(waiting),
        "estimated_wait_minutes": len(waiting) * store.avg_meal_minutes
    }


def list_queue(status: Optional[str] = None) -> List[Dict]:
    result = []
    for q in store.queue.values():
        if status and q.status.value != status:
            continue
        result.append(q.to_dict())
    result.sort(key=lambda x: x["number"])
    return result


def get_queue_item(queue_id: str) -> Optional[Dict]:
    q = store.queue.get(queue_id)
    return q.to_dict() if q else None


def join_queue(guest_name: str, phone: str, guest_count: int) -> Dict:
    store.queue_counter += 1
    qid = generate_id()
    item = QueueItem(
        id=qid, number=store.queue_counter,
        guest_name=guest_name, phone=phone, guest_count=guest_count
    )
    store.queue[qid] = item
    return item.to_dict()


def _find_available_table_for_queue(guest_count: int) -> Optional[str]:
    from . import tables
    available = tables.get_available_tables(guest_count)
    if not available:
        return None
    return available[0]["id"]


def call_next() -> Optional[Dict]:
    waiting = [q for q in store.queue.values() if q.status == QueueStatus.WAITING]
    waiting.sort(key=lambda x: x.number)
    for q in waiting:
        table_id = _find_available_table_for_queue(q.guest_count)
        if table_id:
            q.status = QueueStatus.CALLED
            q.table_id = table_id
            return q.to_dict()
    return None


def call_number(queue_id: str) -> Optional[Dict]:
    q = store.queue.get(queue_id)
    if not q:
        return None
    table_id = _find_available_table_for_queue(q.guest_count)
    if not table_id:
        return None
    q.status = QueueStatus.CALLED
    q.table_id = table_id
    return q.to_dict()


def skip_number(queue_id: str) -> Optional[Dict]:
    q = store.queue.get(queue_id)
    if not q:
        return None
    q.status = QueueStatus.SKIPPED
    return q.to_dict()


def miss_number(queue_id: str) -> Optional[Dict]:
    q = store.queue.get(queue_id)
    if not q:
        return None
    q.status = QueueStatus.MISSED
    return q.to_dict()


def requeue(queue_id: str) -> Optional[Dict]:
    q = store.queue.get(queue_id)
    if not q:
        return None
    q.status = QueueStatus.WAITING
    q.table_id = None
    return q.to_dict()


def serve_queue(queue_id: str) -> Optional[Dict]:
    q = store.queue.get(queue_id)
    if not q:
        return None
    q.status = QueueStatus.SERVED
    if q.table_id:
        t = store.tables.get(q.table_id)
        if t:
            t.status = TableStatus.OCCUPIED
    return q.to_dict()


def cancel_queue(queue_id: str) -> Optional[Dict]:
    q = store.queue.get(queue_id)
    if not q:
        return None
    q.status = QueueStatus.CANCELLED
    return q.to_dict()
