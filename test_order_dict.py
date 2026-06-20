from app import store, OrderStatus
from app import tables as tables_mod
from app import menu as menu_mod
from app import order as order_mod

tables = tables_mod.list_tables()
tid = tables[0]['id']

o = order_mod.create_order(tid)
items = menu_mod.list_menu_items()
order_mod.add_item(o['id'], items[0]['id'], 2, '少辣')

o_dict = order_mod.get_order(o['id'])
print("Order dict keys:", o_dict.keys())
print("Has 'order_items':", 'order_items' in o_dict)
print("Has 'items':", 'items' in o_dict)
if 'order_items' in o_dict:
    print("order_items type:", type(o_dict['order_items']))
    print("order_items:", o_dict['order_items'])
    
# 测试 items 属性访问
try:
    val = o_dict['items']
    print("o_dict['items']:", val)
except KeyError as e:
    print("o_dict['items'] KeyError:", e)
