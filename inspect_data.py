
import json
from collections import defaultdict


def main():
    with open("example_orders.json", encoding="utf-8") as file:
        orders = json.load(file)

    print("JSON type:", type(orders).__name__)

    if not isinstance(orders, list):
        print("Unexpected JSON structure.")
        return

    customers = defaultdict(set)
    items = defaultdict(set)
    order_fields = set()
    item_fields = set()
    invalid_phones = 0
    total_items = 0

    for order in orders:
        order_fields.update(order.keys())

        phone = order.get("phone", "")
        name = order.get("name", "")

        if (
            isinstance(phone, str)
            and len(phone) == 12
            and phone[3] == "-"
            and phone[7] == "-"
            and phone.replace("-", "").isdigit()
        ):
            customers[phone].add(name)
        else:
            invalid_phones += 1

        for item in order.get("items", []):
            item_fields.update(item.keys())
            items[item["name"]].add(item["price"])
            total_items += 1

    name_conflicts = {
        phone: names
        for phone, names in customers.items()
        if len(names) > 1
    }

    price_conflicts = {
        name: prices
        for name, prices in items.items()
        if len(prices) > 1
    }

    print("\nDATASET SUMMARY")
    print("Total orders:", len(orders))
    print("Unique valid customers:", len(customers))
    print("Unique menu items:", len(items))
    print("Total ordered items:", total_items)
    print("Invalid phone numbers:", invalid_phones)
    print("Order fields:", sorted(order_fields))
    print("Item fields:", sorted(item_fields))

    print("\nCUSTOMER NAME CONFLICTS")
    print("Total conflicts:", len(name_conflicts))

    print("\nITEM PRICE CONFLICTS")
    print("Total conflicts:", len(price_conflicts))

    for name, prices in price_conflicts.items():
        print(name, prices)

    print("\nFIRST ORDER")

    if orders:
        print(json.dumps(orders[0], indent=4))


if __name__ == "__main__":
    main()
