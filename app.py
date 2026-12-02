
import streamlit as st
import pandas as pd
from datetime import date

from database import (
    initialize_database,
    get_trains,
    book_ticket,
    get_booking,
    get_booking_history,
    cancel_ticket,
    get_connection
)

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Railway Reservation",
    layout="wide",
    initial_sidebar_state="collapsed"
)

initialize_database()

# ---------------- CUSTOM CSS ----------------


st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #F4F7FC;
    color: #1E293B;
}

/* Main headings */
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4 {
    color: #123B66 !important;
}

/* Normal text */
.stApp p,
.stApp label {
    color: #334155;
}

/* Main title */
.main-title {
    font-size: 34px;
    font-weight: 800;
    color: #123B66 !important;
}

/* Subtitle */
.subtitle {
    color: #475569 !important;
    font-size: 16px;
}

/* Dashboard cards */
.metric-card {
    background-color: #FFFFFF;
    padding: 22px;
    border-radius: 12px;
    border: 1px solid #E2E8F0;
    box-shadow: 0px 2px 8px rgba(0,0,0,0.04);
}

.metric-label {
    color: #475569 !important;
    font-size: 14px;
}

.metric-value {
    color: #123B66 !important;
    font-size: 28px;
    font-weight: bold;
}

/* Train cards */
.train-card {
    background-color: #FFFFFF;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #DCE5F0;
    margin-bottom: 12px;
}

/* All buttons */
.stApp [data-testid="stBaseButton-primary"] {
    background-color: #0F766E !important;
    color: #FFFFFF !important;
    border: none;
}

.stApp [data-testid="stBaseButton-primary"] * {
    color: #FFFFFF !important;
}

.stApp [data-testid="stBaseButton-secondary"] {
    background-color: #E7EEF5 !important;
    color: #123B66 !important;
}

.stApp [data-testid="stBaseButton-secondary"] * {
    color: #123B66 !important;
}


/* Information messages */
[data-testid="stAlert"] {
    background-color: #E3F2FD !important;
    border: 1px solid #90CAF9 !important;
    border-radius: 10px !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div,
[data-testid="stAlert"] svg {
    color: #123B66 !important;
    fill: #123B66 !important;
}


/* Button styling */
.stApp button[kind="secondary"],
.stApp button[kind="primary"] {
    transition: all 0.3s ease !important;
    border-radius: 10px !important;
}

/* Hover effect */
.stApp button[kind="secondary"]:hover,
.stApp button[kind="primary"]:hover {
    background-color: #115E59 !important;
    color: white !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 15px rgba(15, 118, 110, 0.2) !important;
    border-color: #115E59 !important;
}

/* Keep button text white on hover */
.stApp button[kind="secondary"]:hover *,
.stApp button[kind="primary"]:hover * {
    color: white !important;
}


/* Input fields */
.stApp input,
.stApp textarea {
    color: #1E293B !important;
    background-color: #FFFFFF !important;
}



</style>
""", unsafe_allow_html=True)



# ---------------- COMMON HEADER ----------------

st.markdown(
    '<div class="main-title">Railway Ticket Reservation System</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Your journey begins here. Book your tickets with ease.</div>',
    unsafe_allow_html=True
)

page = st.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Search Trains",
        "Book Tickets",
        "Booking History",
        "PNR Enquiry",
        "Cancel Tickets"
    ],
    horizontal=True,
    key="page"
)

st.divider()

cities = [
    "Vijayawada",
    "Hyderabad",
    "Chennai",
    "Bangalore"
]


def navigate_to(page_name):
    st.session_state.page = page_name


def prepare_booking(source, destination, journey_date, train_id):
    st.session_state["booking_prefill"] = {
        "source": source,
        "destination": destination,
        "journey_date": journey_date
    }
    for key in ("book_source", "book_destination", "book_date"):
        st.session_state.pop(key, None)
    st.session_state["book_train_id"] = train_id
    st.session_state.page = "Book Tickets"


# =====================================================
# DASHBOARD
# =====================================================

if page == "Dashboard":

    st.subheader("Welcome to Railway Reservations ")

    st.write("Manage your train journeys from one place.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM trains")
    train_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM bookings
        WHERE status = 'CONFIRMED'
    """)
    booking_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM bookings
        WHERE status = 'CANCELLED'
    """)
    cancelled_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COALESCE(SUM(total_fare), 0)
        FROM bookings
        WHERE status = 'CONFIRMED'
    """)
    revenue = cursor.fetchone()[0]

    conn.close()

    st.markdown("### Reservation Overview")

    c1, c2, c3, c4 = st.columns(4)

    metrics = [
        (c1, " Total Trains", train_count),
        (c2, " Confirmed Bookings", booking_count),
        (c3, " Cancelled Bookings", cancelled_count),
        (c4, " Booking Revenue", f"₹{revenue:,.0f}")
    ]

    for col, label, value in metrics:

        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
            </div>
            """, unsafe_allow_html=True)

    st.write("")
    st.subheader("What would you like to do?")

    with st.container(border=True):
        st.markdown("###  Search Trains")
        st.write("Find trains between your preferred cities.")
        st.button(
            "Explore Trains",
            width="stretch",
            on_click=navigate_to,
            args=("Search Trains",)
        )




# =====================================================
# SEARCH TRAINS
# =====================================================

elif page == "Search Trains":

    st.subheader(" Find Your Train")

    with st.container(border=True):

        c1, c2 = st.columns(2)

        with c1:
            source = st.selectbox("From", cities)

        with c2:
            destination = st.selectbox(
                "To", cities, index=1
            )

        journey_date = st.date_input(
            "Journey Date",
            min_value=date.today()
        )

        search = st.button(
            "Search Available Trains",
            width="stretch"
        )

    if search:

        if source == destination:
            st.error("Source and destination cannot be the same.")

        else:
            trains = get_trains(
                source,
                destination,
                journey_date.isoformat()
            )

            st.divider()
            st.subheader("Available Trains")

            if trains:

                for train in trains:

                    with st.container(border=True):

                        c1, c2, c3, c4 = st.columns([2, 2, 1, 1.4])

                        with c1:
                            st.markdown(
                                f"###  {train['train_name']}"
                            )
                            st.caption(
                                f"Train No: {train['train_number']}"
                            )

                        with c2:
                            st.markdown(
                                f"**{train['departure']} → {train['arrival']}**"
                            )
                            st.caption(
                                f"{train['source']} to {train['destination']}"
                            )

                        with c3:
                            st.markdown(
                                f"### ₹{train['fare']}"
                            )
                            st.caption(
                                f"{train['available_seats']} seats available"
                            )

                        with c4:
                            st.button(
                                "Book this train",
                                key=f"book_train_{train['train_id']}",
                                width="stretch",
                                disabled=train["available_seats"] < 1,
                                on_click=prepare_booking,
                                args=(
                                    source,
                                    destination,
                                    journey_date,
                                    train["train_id"]
                                )
                            )

            else:
                st.warning("No trains found for this route.")


# =====================================================
# BOOK TICKETS
# =====================================================

elif page == "Book Tickets":

    st.subheader(" Book Your Journey")

    booking_prefill = st.session_state.pop("booking_prefill", {})
    source_default = booking_prefill.get("source", cities[0])
    destination_default = booking_prefill.get("destination", cities[1])
    date_default = booking_prefill.get("journey_date", date.today())

    with st.container(border=True):

        c1, c2 = st.columns(2)

        with c1:
            source = st.selectbox(
                "Boarding Station",
                cities,
                index=cities.index(source_default),
                key="book_source"
            )

        with c2:
            destination = st.selectbox(
                "Destination Station", cities,
                index=cities.index(destination_default),
                key="book_destination"
            )

        journey_date = st.date_input(
            "Travel Date",
            min_value=date.today(),
            value=date_default,
            key="book_date"
        )

    if source == destination:

        st.error("Please select different stations.")
        trains = []

    else:
        trains = get_trains(
            source,
            destination,
            journey_date.isoformat()
        )

    if trains:

        train_options = {
            f"{t['train_number']} - {t['train_name']} | "
            f"₹{t['fare']} | {t['available_seats']} seats":
            t for t in trains if t["available_seats"] > 0
        }

        if train_options:

            st.subheader("Select Your Train")

            selected = st.selectbox(
                "Available Trains",
                list(train_options.keys()),
                index=next(
                    (
                        index for index, option in enumerate(train_options.values())
                        if option["train_id"] == st.session_state.get("book_train_id")
                    ),
                    0
                )
            )
            st.session_state.pop("book_train_id", None)

            train = train_options[selected]

            st.info(
                f"Selected: {train['train_name']} | "
                f"{train['departure']} → {train['arrival']}"
            )

            passenger_count = st.number_input(
                "Number of Passengers",
                min_value=1,
                max_value=min(6, train["available_seats"]),
                value=1
            )

            st.subheader("Passenger Information")

            with st.form("new_booking"):

                passengers = []

                for i in range(int(passenger_count)):

                    st.markdown(f"**Passenger {i+1}**")

                    name = st.text_input(
                        "Full Name", key=f"new_name_{i}"
                    )

                    c1, c2 = st.columns(2)

                    with c1:
                        age = st.number_input(
                            "Age",
                            min_value=1,
                            max_value=120,
                            value=18,
                            key=f"new_age_{i}"
                        )

                    with c2:
                        gender = st.selectbox(
                            "Gender",
                            ["Male", "Female", "Other"],
                            key=f"new_gender_{i}"
                        )

                    passengers.append({
                        "name": name,
                        "age": int(age),
                        "gender": gender
                    })

                total = train["fare"] * passenger_count

                st.divider()

                st.markdown(f"### Total Fare: ₹{total}")

                confirm = st.form_submit_button(
                    "Confirm Reservation",
                    width="stretch"
                )

                if confirm:

                    if any(not p["name"].strip() for p in passengers):

                        st.error("Enter all passenger names.")

                    else:

                        try:
                            pnr = book_ticket(
                                train["train_id"],
                                journey_date.isoformat(),
                                passengers
                            )

                            st.success(" Booking Confirmed!")

                            st.markdown(
                                f"### Your PNR: `{pnr}`"
                            )

                            st.write(f"Total Amount: ₹{total}")

                        except ValueError as e:
                            st.error(str(e))

        else:
            st.warning("No available seats for this journey.")


# =====================================================
# PNR ENQUIRY
# =====================================================

elif page == "PNR Enquiry":

    st.subheader(" Check Your Reservation")

    with st.container(border=True):

        pnr = st.text_input(
            "Enter Your PNR Number"
        )

        check = st.button(
            "Check Booking Status",
            width="stretch"
        )

    if check:

        if pnr.strip():

            booking = get_booking(pnr.strip().upper())

            if booking:

                st.success("Booking details retrieved!")

                c1, c2 = st.columns(2)

                with c1:
                    st.markdown("### Journey Details")
                    st.write("**PNR:**", booking["pnr"])
                    st.write("**Train:**", booking["train_name"])
                    st.write("**Train No:**", booking["train_number"])
                    st.write("**From:**", booking["source"])
                    st.write("**To:**", booking["destination"])

                with c2:
                    st.markdown("### Reservation Details")
                    st.write("**Date:**", booking["journey_date"])
                    st.write("**Departure:**", booking["departure"])
                    st.write("**Arrival:**", booking["arrival"])
                    st.write("**Status:**", booking["status"])
                    st.write("**Fare:** ₹", booking["total_fare"])

                st.divider()

                st.subheader("Passenger Details")

                st.dataframe(
                    pd.DataFrame(booking["passengers"]),
                    width="stretch",
                    hide_index=True
                )

            else:
                st.error("Invalid PNR number.")

        else:
            st.warning("Please enter your PNR number.")


# =====================================================
# BOOKING HISTORY
# =====================================================

elif page == "Booking History":

    st.subheader("Booking History")
    bookings = get_booking_history()

    if bookings:
        status_filter = st.selectbox(
            "Filter by booking status",
            ["All statuses", "CONFIRMED", "CANCELLED"],
            format_func=lambda status: {
                "All statuses": "All statuses",
                "CONFIRMED": "Confirmed",
                "CANCELLED": "Cancelled"
            }[status]
        )

        if status_filter != "All statuses":
            bookings = [
                booking for booking in bookings
                if booking["status"] == status_filter
            ]

        if bookings:
            history = pd.DataFrame([
                {
                    "PNR": booking["pnr"],
                    "Train": (
                        f"{booking['train_number']} - {booking['train_name']}"
                    ),
                    "From": booking["source"],
                    "To": booking["destination"],
                    "Journey Date": booking["journey_date"],
                    "Booked On": booking["created_at"],
                    "Passengers": booking["passenger_count"],
                    "Fare": booking["total_fare"],
                    "Status": {
                        "CONFIRMED": "Confirmed",
                        "CANCELLED": "Cancelled"
                    }.get(booking["status"], booking["status"].title())
                }
                for booking in bookings
            ])
            st.dataframe(
                history,
                width="stretch",
                hide_index=True
            )
        else:
            st.info("There are no bookings with this status.")
    else:
        st.info("No bookings have been made yet.")


# =====================================================
# CANCEL TICKETS
# =====================================================

elif page == "Cancel Tickets":

    st.subheader(" Cancel Your Reservation")

    st.warning(
        "Please verify your PNR before cancelling your ticket."
    )

    with st.container(border=True):

        pnr = st.text_input(
            "Enter PNR Number",
            key="cancel_pnr"
        )

        confirm_cancel = st.checkbox(
            "I confirm that I want to cancel this ticket."
        )

        cancel = st.button(
            "Cancel Reservation",
            width="stretch"
        )

    if cancel:

        if not pnr.strip():

            st.warning("Enter your PNR number.")

        elif not confirm_cancel:

            st.warning("Please confirm the cancellation.")

        else:

            try:
                cancel_ticket(pnr.strip().upper())

                st.success(
                    "Your ticket has been cancelled successfully."
                )

            except ValueError as e:
                st.error(str(e))



st.markdown("""
<div class="notice-box">
    ℹ️ Use the navigation bar above to access all reservation services.
</div>
""", unsafe_allow_html=True)