import os
from pathlib import Path

import pandas as pd
from sqlalchemy import select

from factory import db
from main import app
from models import Coupons, Dishe, Dish_Categories, Order, OrderHistory, RewardRedemption, User
from services.loyalty_service import calculate_points_earned


DEFAULT_ADMIN_EMAIL = "admin@hackathon.local"
DEFAULT_ADMIN_PASSWORD = "admin123"
DEFAULT_USER_PASSWORD = "demo123"
DEMO_EMAIL_DOMAIN = "demo.local"


REWARD_CATALOG = [
    {
        "code": "DISC5",
        "title": "5% de desconto",
        "description": "Desconto leve para incentivar o próximo pedido.",
        "value": 5.0,
        "points_required": 70,
        "reward_type": "discount_5_percent",
    },
    {
        "code": "DISC10",
        "title": "10% de desconto",
        "description": "Desconto intermediário para clientes que gostam de economizar.",
        "value": 10.0,
        "points_required": 130,
        "reward_type": "discount_10_percent",
    },
    {
        "code": "DISC25",
        "title": "25% de desconto",
        "description": "Desconto forte para reativar clientes ou premiar alta fidelidade.",
        "value": 25.0,
        "points_required": 250,
        "reward_type": "discount_25_percent",
    },
    {
        "code": "FREEDELIVERY",
        "title": "Entrega grátis",
        "description": "Remove o custo de entrega do próximo pedido.",
        "value": 0.0,
        "points_required": 100,
        "reward_type": "free_delivery",
    },
    {
        "code": "FREEDRINK",
        "title": "Bebida grátis",
        "description": "Crédito para uma bebida no próximo pedido.",
        "value": 10.0,
        "points_required": 80,
        "reward_type": "free_drink",
    },
    {
        "code": "FREEDESSERT",
        "title": "Sobremesa grátis",
        "description": "Crédito para uma sobremesa no próximo pedido.",
        "value": 18.0,
        "points_required": 90,
        "reward_type": "free_dessert",
    },
    {
        "code": "FREESIDE",
        "title": "Acompanhamento grátis",
        "description": "Crédito para batata, pão de alho, nuggets ou outro acompanhamento.",
        "value": 15.0,
        "points_required": 120,
        "reward_type": "free_side_dish",
    },
    {
        "code": "COMBOUPGRADE",
        "title": "Upgrade de combo",
        "description": "Crédito para transformar o pedido em um combo maior.",
        "value": 25.0,
        "points_required": 150,
        "reward_type": "combo_upgrade",
    },
]


def _norm(value: str) -> str:
    return str(value).strip().lower()


def populate_admin_user():
    admin_email = os.getenv("ADMIN_EMAIL", DEFAULT_ADMIN_EMAIL).strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD)

    admin = db.session.scalars(select(User).filter_by(email=admin_email)).first()
    if admin is None:
        admin = User(email=admin_email, name="Admin", role=User.ROLE_ADMIN, points=0)
        db.session.add(admin)

    admin.role = User.ROLE_ADMIN
    admin.password = admin_password
    admin.name = "Admin"
    db.session.commit()

    print(f"Admin user ready: {admin_email} / {admin_password}")


def populate_reward_catalog():
    for item in REWARD_CATALOG:
        reward_type = item["reward_type"]
        coupon = db.session.scalars(select(Coupons).filter_by(reward_type=reward_type)).first()

        if coupon is None:
            coupon = Coupons(reward_type=reward_type)
            db.session.add(coupon)

        coupon.code = item["code"]
        coupon.title = item["title"]
        coupon.description = item["description"]
        coupon.value = item["value"]
        coupon.points_required = item["points_required"]
        coupon.is_active = True

    db.session.commit()
    print(f"Reward catalog ready: {len(REWARD_CATALOG)} rewards")


def _load_targets(targets_csv_path: str | None) -> dict[str, str]:
    if not targets_csv_path:
        return {}

    path = Path(targets_csv_path)
    if not path.exists():
        print(f"Target answer key not found at {path}. Skipping target preview.")
        return {}

    targets = pd.read_csv(path)
    targets.columns = targets.columns.str.strip().str.lower()

    if not {"customer_id", "next_reward_redeemed"}.issubset(targets.columns):
        print("Target answer key does not have customer_id and next_reward_redeemed. Skipping.")
        return {}

    return dict(zip(targets["customer_id"].astype(str), targets["next_reward_redeemed"].astype(str)))


def clear_demo_data():
    """
    Clears seeded demo orders/users so the script can be rerun without duplicates.

    It keeps the admin user and keeps/upserts the reward catalog, dishes and categories.
    """

    demo_users = db.session.scalars(
        select(User).where(User.email.like(f"%@{DEMO_EMAIL_DOMAIN}"))
    ).all()
    demo_user_ids = [user.id for user in demo_users]

    if demo_user_ids:
        db.session.query(OrderHistory).filter(OrderHistory.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
        db.session.query(Order).filter(Order.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
        db.session.query(RewardRedemption).filter(RewardRedemption.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
        db.session.query(User).filter(User.id.in_(demo_user_ids)).delete(synchronize_session=False)
        db.session.commit()

    print(f"Cleared demo users/orders: {len(demo_user_ids)} users")


def _upsert_categories_and_dishes(orders: pd.DataFrame) -> dict[str, Dishe]:
    categories_by_name: dict[str, Dish_Categories] = {}

    for category_name in sorted(orders["dish_category"].dropna().astype(str).unique()):
        normalized = _norm(category_name)
        category = db.session.scalars(select(Dish_Categories).filter_by(name=normalized)).first()
        if category is None:
            category = Dish_Categories(name=normalized)
            db.session.add(category)
            db.session.flush()
        categories_by_name[normalized] = category

    dish_map: dict[str, Dishe] = {}
    dish_summary = (
        orders.groupby("dish_name")
        .agg(
            dish_category=("dish_category", lambda x: x.mode(dropna=True).iloc[0] if len(x.mode(dropna=True)) else "unknown"),
            dish_price=("dish_price", "median"),
        )
        .reset_index()
    )

    for _, row in dish_summary.iterrows():
        dish_name = str(row["dish_name"]).strip()
        normalized_category = _norm(row["dish_category"])
        category = categories_by_name.get(normalized_category)

        dish = db.session.scalars(select(Dishe).filter_by(name=dish_name)).first()
        if dish is None:
            dish = Dishe(name=dish_name)
            db.session.add(dish)

        dish.category_id = category.id if category else None
        dish.price = float(row["dish_price"] or 0.0)
        dish_map[dish_name] = dish

    db.session.commit()
    print(f"Categories ready: {len(categories_by_name)} | Dishes ready: {len(dish_map)}")

    return dish_map


def _bool_from_dataset(value) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    return text in {"1", "true", "yes", "sim"}


def populate_orders_from_csv(
    orders_csv_path: str,
    targets_csv_path: str | None = None,
    max_customers: int | None = None,
):
    path = Path(orders_csv_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Orders CSV not found at {path}. Put orders_test.csv in the backend root "
            "or set ORDERS_CSV_PATH=/path/to/orders_test.csv."
        )

    orders = pd.read_csv(path)
    orders.columns = orders.columns.str.strip().str.lower()

    required_columns = {
        "customer_id",
        "order_datetime",
        "dish_name",
        "dish_category",
        "dish_price",
        "delivery_fee",
        "used_coupon",
        "coupon_discount_value",
        "payment_method",
        "order_period",
        "order_rating",
        "customer_first_name",
    }
    missing = sorted(required_columns - set(orders.columns))
    if missing:
        raise ValueError(f"Orders CSV is missing columns: {missing}")

    orders["order_datetime"] = pd.to_datetime(orders["order_datetime"], errors="coerce")
    for col in ["dish_price", "delivery_fee", "coupon_discount_value", "order_rating"]:
        orders[col] = pd.to_numeric(orders[col], errors="coerce").fillna(0)

    orders["dish_name"] = orders["dish_name"].fillna("unknown")
    orders["dish_category"] = orders["dish_category"].fillna("unknown").astype(str).str.strip().str.lower()
    orders["payment_method"] = orders["payment_method"].fillna("unknown")
    orders["order_period"] = orders["order_period"].fillna("unknown")
    orders["customer_first_name"] = orders["customer_first_name"].fillna("Cliente")

    customer_ids = sorted(orders["customer_id"].astype(str).unique())
    if max_customers is not None and max_customers > 0:
        customer_ids = customer_ids[:max_customers]
        orders = orders[orders["customer_id"].astype(str).isin(customer_ids)]

    target_map = _load_targets(targets_csv_path)
    dish_map = _upsert_categories_and_dishes(orders)

    created_users = 0
    created_orders = 0
    preview_rows = []

    for customer_id, customer_orders in orders.sort_values("order_datetime").groupby("customer_id"):
        customer_id = str(customer_id)
        email = f"{customer_id.lower()}@{DEMO_EMAIL_DOMAIN}"
        first_name = str(customer_orders["customer_first_name"].dropna().iloc[0]).strip() or "Cliente"

        user = User(
            name=f"{first_name} {customer_id}",
            email=email,
            role=User.ROLE_USER,
            points=0,
        )
        user.password = DEFAULT_USER_PASSWORD
        db.session.add(user)
        db.session.flush()
        created_users += 1

        running_points = 0
        for _, row in customer_orders.iterrows():
            dish_name = str(row["dish_name"]).strip()
            dish = dish_map.get(dish_name)
            if dish is None:
                continue

            dish_price = float(row["dish_price"] or 0.0)
            delivery_fee = float(row["delivery_fee"] or 0.0)
            coupon_discount_value = float(row["coupon_discount_value"] or 0.0)
            dish_category = str(row["dish_category"] or "unknown").strip().lower()

            points_earned = calculate_points_earned(
                dish_price=dish_price,
                delivery_fee=delivery_fee,
                coupon_discount_value=coupon_discount_value,
                dish_category=dish_category,
            )
            running_points += points_earned

            rating = row["order_rating"]
            order = Order(
                user_id=user.id,
                dishe_id=dish.id,
                quantity=1,
                payment_method=str(row["payment_method"] or "unknown"),
                period=str(row["order_period"] or "unknown"),
                delivery=delivery_fee,
                coupon_id=None,
                reward_redemption_id=None,
                used_coupom=_bool_from_dataset(row["used_coupon"]),
                dish_price=dish_price,
                coupon_discount_value=coupon_discount_value,
                points_earned=points_earned,
                points_balance_after_order=running_points,
                order_rating=float(rating) if pd.notna(rating) else None,
                created_at=row["order_datetime"].to_pydatetime() if pd.notna(row["order_datetime"]) else None,
            )
            db.session.add(order)
            db.session.flush()

            db.session.add(OrderHistory(user_id=user.id, order_id=order.id, coupon_id=None))
            created_orders += 1

        user.points = running_points
        preview_rows.append(
            {
                "email": email,
                "password": DEFAULT_USER_PASSWORD,
                "points": running_points,
                "answer_key_reward": target_map.get(customer_id),
            }
        )

    db.session.commit()

    print(f"Demo customers created: {created_users}")
    print(f"Demo orders created: {created_orders}")
    print(f"Default customer password: {DEFAULT_USER_PASSWORD}")

    if preview_rows:
        print("\nSample demo logins:")
        for row in preview_rows[:10]:
            print(
                f"- {row['email']} / {row['password']} | points={row['points']} | "
                f"answer_key={row['answer_key_reward']}"
            )

    if target_map:
        print(
            "\nAnswer key loaded. It is useful for evaluating predictions, but it is not "
            "stored in the app tables because production users will not have known targets."
        )


def main():
    populate_admin_user()
    populate_reward_catalog()

    orders_csv_path = os.getenv("ORDERS_CSV_PATH", "orders_test.csv")
    targets_csv_path = os.getenv("REWARD_TARGETS_CSV_PATH", "reward_targets_test_answer_key.csv")

    max_customers_raw = os.getenv("SEED_MAX_CUSTOMERS", "")
    max_customers = int(max_customers_raw) if max_customers_raw.strip() else None

    if Path(orders_csv_path).exists():
        clear_demo_data()
        populate_orders_from_csv(
            orders_csv_path=orders_csv_path,
            targets_csv_path=targets_csv_path,
            max_customers=max_customers,
        )
    else:
        print(
            f"No {orders_csv_path} found. Seeded only admin and reward catalog. "
            "Copy orders_test.csv into the backend folder or set ORDERS_CSV_PATH."
        )


if __name__ == "__main__":
    with app.app_context():
        main()
