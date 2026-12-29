from __future__ import annotations

from pathlib import Path

import bcrypt
import pandas as pd
import streamlit as st
from sqlalchemy import select

from app.config import get_settings
from app.database import get_session_factory
from app.models import Order


st.set_page_config(page_title="Gift Order Report", layout="wide")


def authenticate() -> bool:
    settings = get_settings()
    if st.session_state.get("authenticated"):
        return True

    st.sidebar.header("Admin Access")
    with st.sidebar.form("streamlit-login"):
        username = st.text_input("Username")
        submitted_secret = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        is_valid = username == settings.admin_username and bcrypt.checkpw(
            submitted_secret.encode("utf-8"),
            settings.admin_password_hash.encode("utf-8"),
        )
        if is_valid:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.sidebar.error("Invalid credentials.")

    return False


def load_orders() -> list[Order]:
    session = get_session_factory()()
    try:
        return session.scalars(select(Order).order_by(Order.created_at.desc())).all()
    finally:
        session.close()


def build_dataframe(orders: list[Order]) -> pd.DataFrame:
    columns = [
        "Order ID",
        "Full Name",
        "Email",
        "Phone",
        "Gift",
        "Quantity",
        "Shipping Address",
        "Notes",
        "Consent",
        "Status",
        "Email Notification",
        "Created At (UTC)",
        "Updated At (UTC)",
    ]
    rows = [
        {
            "Order ID": order.id,
            "Full Name": order.full_name,
            "Email": order.email,
            "Phone": order.phone or "",
            "Gift": order.gift_choice,
            "Quantity": order.quantity,
            "Shipping Address": order.shipping_address,
            "Notes": order.notes or "",
            "Consent": order.consent_given,
            "Status": order.status,
            "Email Notification": order.email_notification_status,
            "Created At (UTC)": order.created_at.isoformat(),
            "Updated At (UTC)": order.updated_at.isoformat(),
        }
        for order in orders
    ]
    return pd.DataFrame(rows, columns=columns)


def main() -> None:
    settings = get_settings()
    logo_path = Path(__file__).resolve().parent / "app" / "static" / "logo.png"

    col1, col2 = st.columns([1, 5])
    with col1:
        if logo_path.exists():
            st.image(str(logo_path), width=90)
    with col2:
        st.title(f"{settings.org_name} Gift Order Report")
        st.caption(
            "Optional internal Streamlit report view. Keep the FastAPI app as the primary public web application."
        )

    if not authenticate():
        st.info("Sign in from the sidebar to view order reports.")
        return

    if st.sidebar.button("Log out"):
        st.session_state.clear()
        st.rerun()

    orders = load_orders()
    dataframe = build_dataframe(orders)

    st.subheader("Overview")
    total_orders = len(orders)
    new_orders = sum(order.status == "new" for order in orders)
    pending_orders = sum(order.status == "pending" for order in orders)
    fulfilled_orders = sum(order.status == "fulfilled" for order in orders)

    metric_one, metric_two, metric_three, metric_four = st.columns(4)
    metric_one.metric("Total Orders", total_orders)
    metric_two.metric("New", new_orders)
    metric_three.metric("Pending", pending_orders)
    metric_four.metric("Fulfilled", fulfilled_orders)

    st.subheader("Order Table")
    status_filter = st.selectbox(
        "Filter by status",
        options=["all", "new", "pending", "fulfilled", "cancelled"],
        index=0,
    )

    visible_dataframe = dataframe
    if status_filter != "all" and not dataframe.empty:
        visible_dataframe = dataframe[dataframe["Status"] == status_filter]

    st.dataframe(visible_dataframe, use_container_width=True, hide_index=True)
    st.download_button(
        "Download CSV",
        data=visible_dataframe.to_csv(index=False).encode("utf-8"),
        file_name="gift-orders-report.csv",
        mime="text/csv",
        use_container_width=False,
    )


if __name__ == "__main__":
    main()
