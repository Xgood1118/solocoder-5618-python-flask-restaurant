from . import (store, MenuCategory, MenuItem, Combo, SpicyLevel,
               generate_id, price_to_fen)
from typing import List, Optional, Dict


def list_categories() -> List[Dict]:
    result = [c.to_dict() for c in store.menu_categories.values()]
    result.sort(key=lambda x: x["sort_order"])
    return result


def get_category(category_id: str) -> Optional[Dict]:
    c = store.menu_categories.get(category_id)
    return c.to_dict() if c else None


def create_category(name: str, sort_order: int = 0) -> Dict:
    cid = generate_id()
    cat = MenuCategory(id=cid, name=name, sort_order=sort_order)
    store.menu_categories[cid] = cat
    return cat.to_dict()


def list_menu_items(category_id: Optional[str] = None, include_sold_out: bool = True) -> List[Dict]:
    result = []
    for m in store.menu_items.values():
        if category_id and m.category_id != category_id:
            continue
        if not include_sold_out and m.is_sold_out:
            continue
        result.append(m.to_dict())
    result.sort(key=lambda x: x["name"])
    return result


def get_menu_item(item_id: str) -> Optional[Dict]:
    m = store.menu_items.get(item_id)
    return m.to_dict() if m else None


def create_menu_item(name: str, price_yuan: float, category_id: str,
                     image: str = "", description: str = "",
                     spicy_level: str = "不辣", tags: Optional[List[str]] = None,
                     is_signature: bool = False, is_sold_out: bool = False) -> Dict:
    mid = generate_id()
    item = MenuItem(
        id=mid, name=name, price_fen=price_to_fen(price_yuan),
        category_id=category_id, image=image, description=description,
        spicy_level=SpicyLevel(spicy_level), tags=tags or [],
        is_signature=is_signature, is_sold_out=is_sold_out
    )
    store.menu_items[mid] = item
    return item.to_dict()


def update_menu_item(item_id: str, **kwargs) -> Optional[Dict]:
    m = store.menu_items.get(item_id)
    if not m:
        return None
    if "name" in kwargs:
        m.name = kwargs["name"]
    if "price_yuan" in kwargs:
        m.price_fen = price_to_fen(kwargs["price_yuan"])
    if "category_id" in kwargs:
        m.category_id = kwargs["category_id"]
    if "image" in kwargs:
        m.image = kwargs["image"]
    if "description" in kwargs:
        m.description = kwargs["description"]
    if "spicy_level" in kwargs:
        m.spicy_level = SpicyLevel(kwargs["spicy_level"])
    if "tags" in kwargs:
        m.tags = kwargs["tags"]
    if "is_signature" in kwargs:
        m.is_signature = kwargs["is_signature"]
    if "is_sold_out" in kwargs:
        m.is_sold_out = kwargs["is_sold_out"]
    return m.to_dict()


def toggle_sold_out(item_id: str) -> Optional[Dict]:
    m = store.menu_items.get(item_id)
    if not m:
        return None
    m.is_sold_out = not m.is_sold_out
    return m.to_dict()


def delete_menu_item(item_id: str) -> bool:
    if item_id in store.menu_items:
        del store.menu_items[item_id]
        return True
    return False


def list_combos() -> List[Dict]:
    return [c.to_dict() for c in store.combos.values()]


def create_combo(name: str, price_yuan: float, items: List[Dict], description: str = "") -> Dict:
    cid = generate_id()
    combo = Combo(
        id=cid, name=name, price_fen=price_to_fen(price_yuan),
        items=items, description=description
    )
    store.combos[cid] = combo
    return combo.to_dict()
