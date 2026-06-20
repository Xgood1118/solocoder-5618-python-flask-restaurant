from flask import Flask, render_template

app = Flask(__name__)

with app.app_context():
    test_dict = {"order_items": [1, 2, 3], "name": "test"}
    print("Testing dict attribute access...")
    print(f"test_dict['order_items'] = {test_dict['order_items']}")
    try:
        attr = getattr(test_dict, 'order_items')
        print(f"getattr(test_dict, 'order_items') = {attr}")
    except AttributeError as e:
        print(f"getattr failed: {e}")
    
    print("\nTesting Jinja2 template rendering...")
    try:
        from jinja2 import Template
        t = Template("{% for item in data.order_items %}{{ item }},{% endfor %}")
        result = t.render(data=test_dict)
        print(f"Result: {result}")
    except Exception as e:
        print(f"Template error: {e}")
        import traceback
        traceback.print_exc()
