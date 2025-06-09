import requests
import random
import time
import uuid
from datetime import datetime
from threading import Thread, Lock
import string
from datetime import datetime, timedelta

# ---- Base URLs ----
BASE_USER_URL = "http://localhost:5145/api/Users"
BASE_FLIGHT_URL = "http://localhost:5250/api/Flight"
BASE_RESERVATION_URL = "http://localhost:5177/api/reservation"
BASE_AIRPLANE_URL = "http://localhost:5250/api/Airplane"
HEADERS = {"Content-Type": "application/json"}

# ---- Shared caches & locks ----
user_ids = []
flight_ids = []
airplane_ids = []

lock = Lock()  # thread-safe updates to shared lists

# ---- Actions ----

first_names = ["Agata", "Kasia", "Ola", "Anna", "Magda", "Ewa"]
last_names = ["Nowak", "Kowalska", "Wiśniewska", "Dąbrowska", "Zielińska", "Wójcik"]

def random_date(start_year=1970, end_year=2005):
    start_date = datetime(year=start_year, month=1, day=1)
    end_date = datetime(year=end_year, month=12, day=31)
    random_days = random.randint(0, (end_date - start_date).days)
    return (start_date + timedelta(days=random_days)).strftime('%Y-%m-%d')

def generate_password(length=10):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

def register_user():
    first_name = random.choice(first_names)
    last_name = random.choice(last_names)
    email = f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 100000)}@gmail.com"
    data = {
        "FirstName": first_name,
        "LastName": last_name,
        "Email": email,
        "DateOfBirth": random_date(1980, 2005),
        "Password": generate_password()
    }
    response = requests.post(f"{BASE_USER_URL}/Register", json=data)
    if response.status_code == 200:
        user_id = response.text.strip('"')
        with lock:
            user_ids.append(user_id)
        print(f"[User Registered] {email} -> {user_id}")
    else:
        print(f"[User Registration Failed] {response.status_code}: {response.text}")

def add_airplane():
    seats = random.choice([150, 180, 200])
    data = {
        "numberOfSeats": seats
    }
    response = requests.post(f"{BASE_AIRPLANE_URL}/AddAirplane", json=data)
    if response.status_code == 200:
        airplane_id = response.text.strip('"')
        with lock:
            airplane_ids.append(airplane_id)
        print(f"[Airplane Added] Seats: {seats} -> {airplane_id}")
    else:
        print(f"[Add Airplane Failed] {response.status_code}: {response.text}")

def add_flight():
    with lock:
        if not airplane_ids:
            print("[Skipping Flight Creation] No airplane available.")
            return
        airplane_id = random.choice(airplane_ids)

    date = datetime.now().strftime("%Y-%m-%d")

    data = {
        "departureDate": date,
        "arrivalDate": date,
        "departureAirport": random.choice(["GDN", "WAW"]),
        "arrivalAirport": random.choice(["Munich", "London", "Paris"]),
        "adultPrice": random.randint(400, 900),
        "childPrice": random.randint(200, 450),
        "passengers": random.randint(10, 30),
        "airplane": airplane_id
    }

    response = requests.post(f"{BASE_FLIGHT_URL}/AddFlight", json=data, headers=HEADERS)
    if response.status_code == 200:
        flight_id = response.text.strip('"')
        with lock:
            flight_ids.append(flight_id)
        print(f"[Flight Added] {data['departureAirport']} → {data['arrivalAirport']} -> {flight_id}")
    else:
        print(f"[Add Flight Failed] {response.status_code}: {response.text}")

def get_flights():
    response = requests.get(BASE_FLIGHT_URL)
    if response.status_code == 200:
        flights = response.json()
        print(f"[Flights Retrieved] Count: {len(flights)}")
        with lock:
            for f in flights:
                if 'id' in f:
                    flight_ids.append(f['id'])
    else:
        print(f"[Get Flights Failed] {response.status_code}")

def update_flight():
    with lock:
        if not flight_ids:
            print("[Skipping Flight Update] No flights available.")
            return
        flight_id = random.choice(flight_ids)

    update_url = f"{BASE_FLIGHT_URL}/{flight_id}"
    date = datetime.now().strftime("%Y-%m-%d")

    adultPrice = random.randint(400, 900)
    childPrice = adultPrice * round(random.uniform(0.5, 1.0), 2)

    data = {
        "departureDate": date,
        "arrivalDate": date,
        "departureAirport": random.choice(["GDN", "WAW"]),
        "arrivalAirport": random.choice(["Munich", "London", "Paris"]),
        "adultPrice": adultPrice,
        "childPrice": childPrice,
        "passengers": random.randint(15, 35),
        "airplane": random.choice(airplane_ids) if airplane_ids else "550e8400-e29b-41d4-a716-446655440000"
    }

    response = requests.put(update_url, json=data, headers=HEADERS)
    if response.status_code == 200:
        print(f"[Flight Updated] ID: {flight_id}")
    else:
        print(f"[Flight Update Failed] {response.status_code}: {response.text}")

def make_reservation():
    with lock:
        if not user_ids or not flight_ids:
            print("[Skipping Reservation] No users or flights available.")
            return
        user_id = random.choice(user_ids)
        flight_id = random.choice(flight_ids)

    data = {
        "userId": user_id,
        "flightId": flight_id,
        "reservationDate": datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    }

    response = requests.post(f"{BASE_RESERVATION_URL}/make", json=data, headers=HEADERS)
    if response.status_code == 200:
        print(f"[Reservation Made] User: {user_id} → Flight: {flight_id}")
    else:
        print(f"[Reservation Failed] {response.status_code}: {response.text}")

# ---- Action Pool ----
actions = [
    register_user,
    add_airplane,
    add_flight,
    get_flights,
    make_reservation,
    update_flight
]

# ---- Worker Thread Function ----
def simulation_worker(thread_id, iterations=700, max_delay=2.0):
    for i in range(iterations):
        action = random.choice(actions)
        print(f"[Thread {thread_id}] Action {i + 1}: {action.__name__}")
        try:
            action()
        except Exception as e:
            print(f"[Thread {thread_id} Error] {e}")
        sleep_time = random.uniform(0.3, max_delay)
        print(f"[Thread {thread_id}] Sleeping {sleep_time:.2f}s...\n")
        time.sleep(sleep_time)
    print(f"[Thread {thread_id}] Finished simulation.")

# ---- Launch Simulation ----
def run_multithreaded_simulation(thread_count=5, iterations_per_thread=20):
    print(">>> Starting multithreaded simulation...\n")
    threads = []

    for t_id in range(thread_count):
        thread = Thread(target=simulation_worker, args=(t_id + 1, iterations_per_thread))
        thread.start()
        threads.append(thread)

    for thread in threads:
        thread.join()

    print("\n>>> All threads complete.")

# ---- Run ----
run_multithreaded_simulation(thread_count=8, iterations_per_thread=15)
