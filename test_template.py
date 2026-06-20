from flask import Flask, render_template
import sys
import traceback

app = Flask(__name__)
app.secret_key = "test"

from app import store, OrderStatus
from app import tables as tables_mod
from app import reservation as reservation_mod
from app import queue as queue_mod
from app import menu as menu_mod
from app import order as order_mod
from app import payment as payment_mod
from app import stats as stats_mod

with app.app_context():
    try:
        # 创建测试订单
        tables = tables_mod.list_tables()
        tid = tables[0]['id']
        o = order_mod.create_order(tid)
        items = menu_mod.list_menu_items()
        for i in range(3):
            order_mod.add_item(o['id'], items[i]['id'], 2 if i == 0 else 1, '少辣' if i == 0 else '')
        order_mod.place_order(o['id'])
        o = order_mod.get_order(o['id'])
        print(f"测试订单: {o['id']}, 状态: {o['status']}")
        
        # 测试订单详情页
        print("\n=== 测试订单详情模板 ===")
        try:
            html = render_template("order_detail.html", order=o)
            print("订单详情页渲染成功!")
        except Exception as e:
            print(f"订单详情页渲染失败: {e}")
            traceback.print_exc()
        
        # 测试点餐页（有选中桌位）
        print("\n=== 测试点餐模板 ===")
        try:
            selected_table = tables_mod.get_table(tid)
            table_orders = order_mod.get_orders_by_table(tid, exclude_completed=False)
            categories = menu_mod.list_categories()
            menu_items_list = menu_mod.list_menu_items(include_sold_out=False)
            current_order = None
            pending_orders = [x for x in table_orders if x["status"] == OrderStatus.PENDING.value]
            if pending_orders:
                current_order = pending_orders[0]
            
            html = render_template("orders.html",
                                   tables=tables,
                                   selected_table=selected_table,
                                   table_orders=table_orders,
                                   current_order=current_order,
                                   categories=categories,
                                   menu_items=menu_items_list)
            print("点餐页渲染成功!")
        except Exception as e:
            print(f"点餐页渲染失败: {e}")
            traceback.print_exc()
        
        # 测试结账页
        print("\n=== 测试结账模板 ===")
        try:
            selected_order_ids = [o['id']]
            selected_orders = [order_mod.get_order(oid) for oid in selected_order_ids]
            active_orders = order_mod.list_orders(status=None)
            active_orders = [x for x in active_orders if x["status"] not in [OrderStatus.COMPLETED.value, OrderStatus.CANCELLED.value]]
            calc = payment_mod.calculate_total(selected_order_ids)
            
            html = render_template("payment.html",
                                   active_orders=active_orders,
                                   selected_order_ids=selected_order_ids,
                                   selected_orders=selected_orders,
                                   calc=calc,
                                   disc=None,
                                   discount_applied=False,
                                   discount_type="",
                                   discount_value=0,
                                   receipt=None)
            print("结账页渲染成功!")
        except Exception as e:
            print(f"结账页渲染失败: {e}")
            traceback.print_exc()
            
    except Exception as e:
        print(f"测试出错: {e}")
        traceback.print_exc()
