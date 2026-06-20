from app import store, order_mod, tables_mod, menu_mod, reservation_mod
from datetime import datetime, timedelta

tables = tables_mod.list_tables()
tid = tables[0]['id']
print(f'桌位ID: {tid}, 桌号: {tables[0]["number"]}')

o = order_mod.create_order(tid)
print(f'订单ID: {o["id"]}')

items = menu_mod.list_menu_items()
for i in range(3):
    order_mod.add_item(o['id'], items[i]['id'], 2 if i == 0 else 1, '少辣' if i == 0 else '')

o = order_mod.get_order(o['id'])
print(f'订单状态: {o["status"]}')
print(f'菜品数量: {len(o["items"])}')
print(f'总金额: {o["total_yuan"]}')

order_mod.place_order(o['id'])
o = order_mod.get_order(o['id'])
print(f'下单后状态: {o["status"]}')

print(f'桌位ID: {tid}')
print(f'订单ID: {o["id"]}')

# 创建一个订位（1小时后到店，用于测试提醒）
future_time = (datetime.now() + timedelta(minutes=62)).strftime('%Y-%m-%d %H:%M')
try:
    r = reservation_mod.create_reservation('张三', '13800138000', 4, future_time, 90, '测试订位')
    print(f'订位ID: {r["id"]}, 状态: {r["status"]}')
except Exception as e:
    print(f'订位创建失败: {e}')

print('\n=== 测试数据已创建 ===')
print(f'测试订单: {o["id"]}')
print(f'测试桌位: {tables[0]["number"]}号')
