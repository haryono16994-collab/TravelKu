from flask import Flask, render_template, request, session, redirect
import requests
from datetime import datetime

app = Flask(__name__)
app.secret_key = "travelku_secret_key"

# ==============================
# AMADEUS CONFIG
# ==============================
AMADEUS_API_KEY = "FGUq7hi7TkbTkPPlALfRGEYHCjVm1XCU"
AMADEUS_API_SECRET = "XTVApj0eh0SvGekt"
AMADEUS_BASE_URL = "https://test.api.amadeus.com"

# ==============================
# ACCESS TOKEN
# ==============================
def get_access_token():
    url = f"{AMADEUS_BASE_URL}/v1/security/oauth2/token"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {
        "grant_type": "client_credentials",
        "client_id": AMADEUS_API_KEY,
        "client_secret": AMADEUS_API_SECRET
    }
    r = requests.post(url, headers=headers, data=data)
    r.raise_for_status()
    return r.json()["access_token"]

# ==============================
# HELPERS & FILTERS
# ==============================
def usd_to_idr(usd):
    return int(float(usd) * 15500)

@app.template_filter('datetime')
def format_datetime(value, format_str="%d %b %Y • %H:%M"):
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value.replace("Z", ""))
        return dt.strftime(format_str)
    except Exception:
        return value

# ==============================
# SEARCH FLIGHTS
# ==============================
def search_flights(origin, destination, date):
    try:
        token = get_access_token()
        url = f"{AMADEUS_BASE_URL}/v2/shopping/flight-offers"
        headers = {"Authorization": f"Bearer {token}"}
        params = {
            "originLocationCode": origin,
            "destinationLocationCode": destination,
            "departureDate": date,
            "adults": 1,
            "currencyCode": "USD",
            "max": 5
        }

        r = requests.get(url, headers=headers, params=params)
        r.raise_for_status()

        flights = r.json().get("data", [])
        for idx, f in enumerate(flights):
            f["id"] = f"flight_{idx}"
            usd = float(f["price"]["total"])
            f["price"]["idr"] = usd_to_idr(usd)
        return flights
    except Exception as e:
        print(f"Error search: {e}")
        return []

# ==============================
# ROUTES
# ==============================
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/products", methods=["GET", "POST"])
def products():
    flights = []
    if request.method == "POST":
        origin = request.form.get("origin", "").upper()
        destination = request.form.get("destination", "").upper()
        date = request.form.get("date")
        if origin and destination and date:
            flights = search_flights(origin, destination, date)
            session["flights"] = flights
    return render_template("products.html", flights=flights)

@app.route("/detail/<string:flight_id>")
def detail(flight_id):
    flights = session.get("flights", [])
    flight = next((f for f in flights if f["id"] == flight_id), None)
    if not flight:
        return "Flight not found", 404
    return render_template("detail.html", flight=flight)

@app.route("/add-to-cart/<string:flight_id>")
def add_to_cart(flight_id):
    flights = session.get("flights", [])
    cart = session.get("cart", [])
    flight = next((f for f in flights if f["id"] == flight_id), None)
    if flight:
        cart.append(flight)
        session["cart"] = cart
    return redirect("/cart")

@app.route("/cart")
def cart():
    cart = session.get("cart", [])
    total = sum(f["price"]["idr"] for f in cart)
    return render_template("cart.html", cart=cart, total=total)

@app.route("/checkout/<string:flight_id>")
def checkout(flight_id):
    flights = session.get("flights", [])
    cart = session.get("cart", [])
    flight = next((f for f in flights if f["id"] == flight_id), None)
    if not flight:
        flight = next((f for f in cart if f["id"] == flight_id), None)
    if not flight:
        return "Flight tidak ditemukan", 404
    return render_template("checkout.html", flight=flight)

@app.route("/remove-from-cart/<string:flight_id>")
def remove_from_cart(flight_id):
    cart = session.get("cart", [])
    cart = [f for f in cart if f["id"] != flight_id]
    session["cart"] = cart
    return redirect("/cart")

@app.route("/clear-cart")
def clear_cart():
    session["cart"] = []
    return redirect("/cart")

@app.route("/checkout-cart")
def checkout_cart():
    cart = session.get("cart", [])
    if not cart:
        return redirect("/cart")
    for flight in cart:
        if 'passenger_name' not in flight:
            flight['passenger_name'] = "GUEST USER"
    return render_template("checkout_cart.html", cart=cart)

# --- INI TAMBAHANNYA ---
@app.route("/about")
def about():
    return render_template("about.html")
@app.route("/contact")
def contact():
    return render_template("contact.html")
# -----------------------

if __name__ == "__main__":
    app.run(debug=True)