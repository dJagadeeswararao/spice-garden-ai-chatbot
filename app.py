
import os
import sqlite3
import streamlit as st
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types

# CONFIGURATION
load_dotenv()

st.set_page_config(
    page_title="Spice Garden Restaurant",
    page_icon="🍽️",
    layout="centered"
)

st.title("🍽️ Spice Garden Restaurant")
st.subheader("Your AI Restaurant Assistant")
st.write("Ask us about our menu, prices and table bookings.")

# API KEY
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    try:
        API_KEY = st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        API_KEY = None

# DATABASE
def create_database():
    conn = sqlite3.connect("restaurant.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            booking_date TEXT NOT NULL,
            booking_time TEXT NOT NULL,
            guests INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            requirement TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def save_booking(name, phone, date, time, guests):
    conn = sqlite3.connect("restaurant.db")
    conn.execute("""
        INSERT INTO bookings
        (name, phone, booking_date, booking_time, guests, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (name, phone, date, time, guests,
          datetime.now().isoformat(timespec="seconds")))
    conn.commit()
    conn.close()


def save_enquiry(name, phone, requirement):
    conn = sqlite3.connect("restaurant.db")
    conn.execute("""
        INSERT INTO enquiries
        (name, phone, requirement, created_at)
        VALUES (?, ?, ?, ?)
    """, (name, phone, requirement,
          datetime.now().isoformat(timespec="seconds")))
    conn.commit()
    conn.close()


create_database()

# BUSINESS INFORMATION
try:
    with open("business_info.txt", "r", encoding="utf-8") as file:
        BUSINESS_INFO = file.read()
except FileNotFoundError:
    BUSINESS_INFO = "Spice Garden Restaurant, Vijayawada."

# CHATBOT
st.divider()
st.header("💬 Chat with us")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask about our restaurant...")

if prompt:
    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if not API_KEY:
            st.error("Gemini API key is missing.")
        else:
            try:
                client = genai.Client(api_key=API_KEY)

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=f"""
                        You are the friendly assistant for Spice Garden
                        Restaurant.

                        Business information:
                        {BUSINESS_INFO}

                        Only answer using the information provided.
                        Never invent prices, menu items or timings.
                        Never claim a booking is confirmed.
                        Keep answers helpful and concise.
                        """
                    )
                )

                answer = response.text or "Please try again."
                st.markdown(answer)

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )

            except Exception as error:
                st.error(f"AI Error: {error}")

# BOOKING FORM
st.divider()
st.header("📅 Request a Table Booking")

with st.form("booking_form"):
    name = st.text_input("Customer Name")
    phone = st.text_input("Phone Number")
    date = st.date_input("Booking Date", min_value=datetime.now().date())
    time = st.selectbox(
        "Booking Time",
        ["11:00 AM", "12:00 PM", "1:00 PM",
         "2:00 PM", "6:00 PM", "7:00 PM",
         "8:00 PM", "9:00 PM"]
    )
    guests = st.number_input(
        "Number of Guests", min_value=1, max_value=20, value=2
    )

    submitted = st.form_submit_button("Submit Booking Request")

    if submitted:
        if name.strip() and phone.strip():
            save_booking(name, phone, str(date), time, int(guests))
            st.success(
                "Booking request received! Staff will contact you "
                "to confirm availability."
            )
        else:
            st.error("Please enter your name and phone number.")

# ENQUIRY FORM
st.divider()
st.header("📩 Submit a Business Enquiry")

with st.form("enquiry_form"):
    customer = st.text_input("Your Name")
    customer_phone = st.text_input("Your Phone Number")
    requirement = st.text_area("Your Requirements")

    enquiry_submitted = st.form_submit_button("Submit Enquiry")

    if enquiry_submitted:
        if customer.strip() and customer_phone.strip() and requirement.strip():
            save_enquiry(customer, customer_phone, requirement)
            st.success("Your enquiry has been submitted successfully!")
        else:
            st.error("Please complete all fields.")

st.divider()
st.caption("Spice Garden Restaurant | AI Customer Support")
