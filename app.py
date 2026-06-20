from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from app import store
from app import tables as tables_mod
from app import reservation as reservation_mod
from app import queue as queue_mod
from app import menu as menu_mod
from app import order as order_mod
from app import payment as payment_mod
from app import stats as stats_mod
from app import OrderStatus
from datetime import datetime
import json
import threading
import time
import logging

app = Flask(__name__)
app.secret_key = "restaurant-secret-key-2024"

logger = logging.getLogger(__name__)


def _reminder_worker():
    while True:
        try:
            with app.app_context():
                reservation_mod.check_and_send_reminders()
        except Exception as e:
            logger.error(f"Reminder check error: {e}")
        time.sleep(60)


reminder_thread = threading.Thread(target=_reminder_worker, daemon=True)
reminder_thread.start()


@app.route("/")
def index():
    data = stats_mod.dashboard()
    return render_template("index.html", data=data)


@app.route("/tables")
def tables_page():
    location = request.args.get("location", "")
    status = request.args.get("status", "")
    tables = tables_mod.list_tables(location or None, status or None)
    return render_template("tables.html", tables=tables, filters={"location": location, "status": status})


@app.route("/tables/<table_id>/status", methods=["POST"])
def table_set_status(table_id):
    status = request.form.get("status", "空闲")
    tables_mod.set_table_status(table_id, status)
    flash("桌位状态已更新", "success")
    return redirect(url_for("tables_page"))


@app.route("/reservations")
def reservations_page():
    status = request.args.get("status", "")
    reservations = reservation_mod.list_reservations(status or None)
    return render_template("reservations.html", reservations=reservations)


@app.route("/reservations/create", methods=["POST"])
def reservation_create():
    try:
        guest_name = request.form["guest_name"]
        phone = request.form["phone"]
        guest_count = int(request.form["guest_count"])
        arrival_time = request.form["arrival_time"]
        duration = int(request.form.get("duration_minutes", 90))
        notes = request.form.get("notes", "")
        reservation_mod.create_reservation(guest_name, phone, guest_count, arrival_time, duration, notes)
        flash("订位成功，已发送确认短信（Mock）", "success")
    except ValueError as e:
        flash(f"订位失败：{e}", "error")
    except Exception as e:
        flash(f"订位失败：{e}", "error")
    return redirect(url_for("reservations_page"))


@app.route("/reservations/<reservation_id>/cancel", methods=["POST"])
def reservation_cancel(reservation_id):
    reservation_mod.cancel_reservation(reservation_id)
    flash("订位已取消", "info")
    return redirect(url_for("reservations_page"))


@app.route("/reservations/<reservation_id>/arrive", methods=["POST"])
def reservation_arrive(reservation_id):
    reservation_mod.confirm_arrival(reservation_id)
    flash("客人已到店", "success")
    return redirect(url_for("reservations_page"))


@app.route("/queue")
def queue_page():
    queue_info = queue_mod.get_queue_info()
    queue_list = queue_mod.list_queue()
    called_list = queue_mod.list_queue("已叫号")
    current_called = None
    if called_list:
        last_called = called_list[-1]
        t = store.tables.get(last_called.get("table_id", ""))
        current_called = {
            "number": last_called["number"],
            "table_number": t.number if t else "前台"
        }
    return render_template("queue.html", queue_info=queue_info, queue_list=queue_list, current_called=current_called)


@app.route("/queue/join", methods=["POST"])
def queue_join():
    guest_name = request.form["guest_name"]
    phone = request.form["phone"]
    guest_count = int(request.form["guest_count"])
    q = queue_mod.join_queue(guest_name, phone, guest_count)
    flash(f"取号成功！您的号码是 {q['number']} 号", "success")
    return redirect(url_for("queue_page"))


@app.route("/queue/call-next", methods=["POST"])
def queue_call_next():
    q = queue_mod.call_next()
    if q:
        flash(f"已叫 {q['number']} 号", "success")
    else:
        flash("暂无可叫的号或没有空桌位", "info")
    return redirect(url_for("queue_page"))


@app.route("/queue/<queue_id>/call", methods=["POST"])
def queue_call(queue_id):
    q = queue_mod.call_number(queue_id)
    if q:
        flash(f"已叫 {q['number']} 号", "success")
    else:
        flash("没有可用桌位", "error")
    return redirect(url_for("queue_page"))


@app.route("/queue/<queue_id>/serve", methods=["POST"])
def queue_serve(queue_id):
    queue_mod.serve_queue(queue_id)
    flash("客人已就座", "success")
    return redirect(url_for("queue_page"))


@app.route("/queue/<queue_id>/miss", methods=["POST"])
def queue_miss(queue_id):
    queue_mod.miss_number(queue_id)
    flash("已标记为过号", "info")
    return redirect(url_for("queue_page"))


@app.route("/queue/<queue_id>/skip", methods=["POST"])
def queue_skip(queue_id):
    queue_mod.skip_number(queue_id)
    flash("已跳过此号", "info")
    return redirect(url_for("queue_page"))


@app.route("/queue/<queue_id>/requeue", methods=["POST"])
def queue_requeue(queue_id):
    queue_mod.requeue(queue_id)
    flash("已重新排队", "success")
    return redirect(url_for("queue_page"))


@app.route("/queue/<queue_id>/cancel", methods=["POST"])
def queue_cancel(queue_id):
    queue_mod.cancel_queue(queue_id)
    flash("已取消排队", "info")
    return redirect(url_for("queue_page"))


@app.route("/menu")
def menu_page():
    category_id = request.args.get("category_id", "")
    categories = menu_mod.list_categories()
    menu_items = menu_mod.list_menu_items(category_id or None, include_sold_out=True)
    return render_template("menu.html", categories=categories, menu_items=menu_items, current_category=category_id)


@app.route("/menu/<item_id>/toggle-soldout", methods=["POST"])
def menu_toggle_soldout(item_id):
    item = menu_mod.toggle_sold_out(item_id)
    if item:
        flash(f"{item['name']} 已{'售罄' if item['is_sold_out'] else '恢复供应'}", "success")
    return redirect(url_for("menu_page"))


@app.route("/orders")
def orders_page():
    table_id = request.args.get("table_id", "")
    tables = tables_mod.list_tables()
    selected_table = None
    table_orders = []
    current_order = None
    categories = []
    menu_items_list = []

    if table_id:
        selected_table = tables_mod.get_table(table_id)
        if selected_table:
            table_orders = order_mod.get_orders_by_table(table_id, exclude_completed=False)
            pending_orders = [o for o in table_orders if o["status"] == OrderStatus.PENDING.value]
            if pending_orders:
                current_order = pending_orders[0]
            categories = menu_mod.list_categories()
            menu_items_list = menu_mod.list_menu_items(include_sold_out=False)

    return render_template("orders.html",
                           tables=tables,
                           selected_table=selected_table,
                           table_orders=table_orders,
                           current_order=current_order,
                           categories=categories,
                           menu_items=menu_items_list)


@app.route("/orders/create", methods=["POST"])
def order_create():
    table_id = request.form["table_id"]
    try:
        o = order_mod.create_order(table_id)
        return redirect(url_for("orders_page", table_id=table_id))
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("orders_page"))


@app.route("/orders/<order_id>/add-item", methods=["POST"])
def order_add_item(order_id):
    menu_item_id = request.form["menu_item_id"]
    quantity = int(request.form.get("quantity", 1))
    notes = request.form.get("notes", "")
    try:
        o = order_mod.add_item(order_id, menu_item_id, quantity, notes)
        if o:
            return redirect(url_for("orders_page", table_id=o["table_id"]))
    except ValueError as e:
        flash(str(e), "error")
    o = order_mod.get_order(order_id)
    return redirect(url_for("orders_page", table_id=o["table_id"] if o else ""))


@app.route("/orders/<order_id>/remove-item/<item_id>", methods=["POST"])
def order_remove_item(order_id, item_id):
    o = order_mod.remove_item(order_id, item_id)
    if o:
        return redirect(url_for("orders_page", table_id=o["table_id"]))
    return redirect(url_for("orders_page"))


@app.route("/orders/<order_id>/place", methods=["POST"])
def order_place(order_id):
    try:
        o = order_mod.place_order(order_id)
        if o:
            flash("订单已下单", "success")
            return redirect(url_for("orders_page", table_id=o["table_id"]))
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("orders_page"))


@app.route("/orders/<order_id>/serve-item/<item_id>", methods=["POST"])
def order_serve_item(order_id, item_id):
    o = order_mod.mark_item_served(order_id, item_id)
    if o:
        return redirect(url_for("orders_page", table_id=o["table_id"]))
    return redirect(url_for("orders_page"))


@app.route("/orders/<order_id>/refund-item/<item_id>", methods=["POST"])
def order_refund_item(order_id, item_id):
    o = order_mod.refund_item(order_id, item_id)
    if o:
        flash("已退菜", "info")
        return redirect(url_for("orders_page", table_id=o["table_id"]))
    return redirect(url_for("orders_page"))


@app.route("/orders/<order_id>")
def order_detail(order_id):
    o = order_mod.get_order(order_id)
    if not o:
        flash("订单不存在", "error")
        return redirect(url_for("orders_page"))
    return render_template("order_detail.html", order=o)


@app.route("/payment")
def payment_page():
    order_ids_param = request.args.get("order_ids", "")
    selected_order_ids = [oid for oid in order_ids_param.split(",") if oid] if order_ids_param else []
    active_orders = order_mod.list_orders(status=None)
    active_orders = [o for o in active_orders if o["status"] not in [OrderStatus.COMPLETED.value, OrderStatus.CANCELLED.value]]
    selected_orders = []
    calc = {"total_fen": 0, "total_yuan": "0.00"}
    disc = None
    discount_applied = False
    discount_type = request.args.get("discount_type", "")
    discount_value = request.args.get("discount_value", 0, type=float)
    receipt = None

    for oid in selected_order_ids:
        o = order_mod.get_order(oid)
        if o:
            selected_orders.append(o)

    if selected_orders:
        calc = payment_mod.calculate_total(selected_order_ids)
        if discount_type:
            disc = payment_mod.apply_discount(calc["total_fen"], discount_type, discount_value)
            discount_applied = True

    return render_template("payment.html",
                           active_orders=active_orders,
                           selected_order_ids=selected_order_ids,
                           selected_orders=selected_orders,
                           calc=calc,
                           disc=disc,
                           discount_applied=discount_applied,
                           discount_type=discount_type,
                           discount_value=discount_value,
                           receipt=receipt)


@app.route("/payment/apply-discount", methods=["POST"])
def payment_apply_discount():
    order_ids = request.form.get("order_ids", "").split(",")
    order_ids = [oid for oid in order_ids if oid]
    discount_type = request.form.get("discount_type", "")
    discount_value = request.form.get("discount_value", 0, type=float)
    params = {"order_ids": ",".join(order_ids)}
    if discount_type:
        params["discount_type"] = discount_type
        if discount_value:
            params["discount_value"] = discount_value
    return redirect(url_for("payment_page", **params))


@app.route("/payment/submit", methods=["POST"])
def payment_submit():
    order_ids_str = request.form.get("order_ids", "")
    order_ids = [oid for oid in order_ids_str.split(",") if oid]
    method = request.form["method"]
    discount_type = request.form.get("discount_type", "")
    discount_value = request.form.get("discount_value", 0, type=float)
    try:
        p = payment_mod.create_payment(order_ids, method, discount_type, discount_value)
        receipt = payment_mod.generate_receipt(p["id"])
        payment_mod.mark_receipt_printed(p["id"])
        flash("支付成功！", "success")
        active_orders = order_mod.list_orders()
        active_orders = [o for o in active_orders if o["status"] not in [OrderStatus.COMPLETED.value, OrderStatus.CANCELLED.value]]
        calc = payment_mod.calculate_total(order_ids)
        disc = None
        discount_applied = False
        if discount_type:
            disc = p
            discount_applied = True
        return render_template("payment.html",
                               active_orders=active_orders,
                               selected_order_ids=[],
                               selected_orders=[],
                               calc=calc,
                               disc=disc,
                               discount_applied=discount_applied,
                               discount_type="",
                               discount_value=0,
                               receipt=receipt)
    except Exception as e:
        flash(f"支付失败：{e}", "error")
        return redirect(url_for("payment_page", order_ids=order_ids_str))


@app.route("/payment/split/aa")
def payment_split_aa():
    order_ids = request.args.get("order_ids", "").split(",")
    order_ids = [oid for oid in order_ids if oid]
    person_count = request.args.get("person_count", 2, type=int)
    result = payment_mod.split_bill_aa(order_ids, person_count)
    return jsonify(result)


@app.route("/payment/split/by-order")
def payment_split_by_order():
    order_ids = request.args.get("order_ids", "").split(",")
    order_ids = [oid for oid in order_ids if oid]
    result = payment_mod.split_bill_by_order(order_ids)
    return jsonify(result)


@app.route("/history")
def history_page():
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    table_id = request.args.get("table_id", "")
    min_amount = request.args.get("min_amount", None, type=float)
    max_amount = request.args.get("max_amount", None, type=float)
    orders = stats_mod.history_orders(
        date_from or None, date_to or None,
        table_id or None, None,
        min_amount, max_amount
    )
    tables = tables_mod.list_tables()
    filters = {
        "date_from": date_from, "date_to": date_to,
        "table_id": table_id, "min_amount": min_amount, "max_amount": max_amount
    }
    return render_template("history.html", orders=orders, tables=tables, filters=filters)


@app.route("/customer/<table_id>")
def customer_order(table_id):
    t = tables_mod.get_table(table_id)
    if not t:
        return "桌位不存在", 404
    categories = menu_mod.list_categories()
    dishes = menu_mod.list_menu_items(include_sold_out=False)
    menu_data = json.dumps({
        "categories": categories,
        "dishes": dishes
    }, ensure_ascii=False)
    return render_template("customer_order.html",
                           table_id=table_id,
                           table_number=t["number"],
                           menu_data=menu_data)


@app.route("/customer/submit", methods=["POST"])
def customer_submit():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "无效数据"}), 400
    table_id = data.get("table_id", "")
    items = data.get("items", [])
    notes = data.get("notes", "")
    if not table_id or not items:
        return jsonify({"success": False, "message": "缺少必要信息"}), 400
    t = store.tables.get(table_id)
    if not t:
        return jsonify({"success": False, "message": "桌位不存在"}), 400

    existing = order_mod.get_orders_by_table(table_id, exclude_completed=True)
    pending = [o for o in existing if o["status"] == OrderStatus.PENDING.value]
    if pending:
        order_id = pending[0]["id"]
    else:
        o = order_mod.create_order(table_id, waiter="顾客扫码")
        order_id = o["id"]

    for it in items:
        mid = it.get("menu_item_id", "")
        qty = it.get("quantity", 1)
        if mid and qty > 0:
            try:
                order_mod.add_item(order_id, mid, qty, notes if it == items[-1] else "")
            except ValueError as e:
                return jsonify({"success": False, "message": str(e)}), 400

    try:
        order_mod.place_order(order_id)
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400

    logger.info(f"[顾客下单] 桌{t.number}号 订单{order_id[:8]}")
    return jsonify({"success": True, "order_id": order_id})


if __name__ == "__main__":
    print("=" * 50)
    print("  小餐厅订位+点餐系统启动中...")
    print("  访问地址: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(host="0.0.0.0", port=8180, debug=True)
