from . import store, Table, TableStatus, TableLocation, generate_id
from typing import List, Optional, Dict


def list_tables(location: Optional[str] = None, status: Optional[str] = None) -> List[Dict]:
    result = []
    for t in store.tables.values():
        if location and t.location.value != location:
            continue
        if status and t.status.value != status:
            continue
        result.append(t.to_dict())
    result.sort(key=lambda x: x["number"])
    return result


def get_table(table_id: str) -> Optional[Dict]:
    t = store.tables.get(table_id)
    return t.to_dict() if t else None


def get_table_by_number(number: str) -> Optional[Dict]:
    for t in store.tables.values():
        if t.number == number:
            return t.to_dict()
    return None


def create_table(number: str, capacity: int, location: str) -> Dict:
    tid = generate_id()
    loc = TableLocation(location)
    table = Table(id=tid, number=number, capacity=capacity, location=loc)
    store.tables[tid] = table
    return table.to_dict()


def update_table(table_id: str, **kwargs) -> Optional[Dict]:
    t = store.tables.get(table_id)
    if not t:
        return None
    if "number" in kwargs:
        t.number = kwargs["number"]
    if "capacity" in kwargs:
        t.capacity = kwargs["capacity"]
    if "location" in kwargs:
        t.location = TableLocation(kwargs["location"])
    if "status" in kwargs:
        t.status = TableStatus(kwargs["status"])
        t.is_available = t.status not in [TableStatus.MAINTENANCE]
    return t.to_dict()


def set_table_status(table_id: str, status: str) -> Optional[Dict]:
    return update_table(table_id, status=status)


def delete_table(table_id: str) -> bool:
    if table_id in store.tables:
        del store.tables[table_id]
        return True
    return False


def get_available_tables(guest_count: int) -> List[Dict]:
    result = []
    for t in store.tables.values():
        if not t.is_available:
            continue
        if t.status != TableStatus.IDLE:
            continue
        if t.capacity < guest_count:
            continue
        result.append(t.to_dict())
    result.sort(key=lambda x: (x["capacity"] - guest_count, x["number"]))
    return result
