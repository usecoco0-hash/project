"""
Superstore Dashboard — Atlas of Insights
Run: python app.py
Visit: http://127.0.0.1:5000
Login: admin / atlas2024  or  demo / demo123
"""

import os
import json
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import pandas as pd
from functools import wraps

app = Flask(__name__)

# ── Secret key: use env var in production ─────────────────
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-in-production-" + "x" * 32)

# ── Load & prepare data ───────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(os.path.join(BASE_DIR, "data", "superstore.csv"))
df.columns = df.columns.str.strip()
df["Order Date"] = pd.to_datetime(df["Order Date"], dayfirst=False)
df["Ship Date"]  = pd.to_datetime(df["Ship Date"],  dayfirst=False)
df["Year"]       = df["Order Date"].dt.year
df["Quarter"]    = df["Order Date"].dt.to_period("Q")
df["ShipDays"]   = (df["Ship Date"] - df["Order Date"]).dt.days

INR = 83
def inr(x): return round(float(x) * INR, 2)

# ── Auth ──────────────────────────────────────────────────
# In production: store hashed passwords in a database
USERS = {
    "admin": "atlas2024",
    "demo":  "demo123",
}

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Auth routes ───────────────────────────────────────────
@app.route("/", methods=["GET"])
def root():
    return redirect(url_for("dashboard") if session.get("user") else url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("dashboard"))
    error = ""
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        if USERS.get(u) == p:
            session["user"] = u
            return redirect(url_for("dashboard"))
        error = "Invalid username or password."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ── Page routes ───────────────────────────────────────────
@app.route("/dashboard")
@login_required
def dashboard():
    regions  = sorted(df["Region"].dropna().unique().tolist())
    years    = sorted(df["Year"].dropna().unique().tolist())
    segments = sorted(df["Segment"].dropna().unique().tolist())
    return render_template("index.html", regions=regions, years=years, segments=segments, user=session["user"])

@app.route("/analytics")
@login_required
def analytics():
    categories = sorted(df["Category"].dropna().unique().tolist())
    subcats    = sorted(df["Sub-Category"].dropna().unique().tolist())
    ship_modes = sorted(df["Ship Mode"].dropna().unique().tolist())
    regions    = sorted(df["Region"].dropna().unique().tolist())
    states     = sorted(df["State"].dropna().unique().tolist())
    return render_template("analytics.html", categories=categories, subcats=subcats,
        ship_modes=ship_modes, regions=regions, states=states, user=session["user"])

@app.route("/tips")
@login_required
def tips():
    return render_template("tips.html", user=session["user"])

@app.route("/errors")
@login_required
def errors_page():
    return render_template("errors.html", user=session["user"])

@app.route("/chatbot")
@login_required
def chatbot():
    return render_template("chatbot.html", user=session["user"])


# ── API: Dashboard charts ─────────────────────────────────
@app.route("/chart-data")
@login_required
def chart_data():
    region  = request.args.get("region",  "All")
    year    = request.args.get("year",    "All")
    segment = request.args.get("segment", "All")
    f = df.copy()
    if region  != "All": f = f[f["Region"]  == region]
    if year    != "All": f = f[f["Year"]    == int(year)]
    if segment != "All": f = f[f["Segment"] == segment]

    total_sales     = inr(f["Sales"].sum())
    total_profit    = inr(f["Profit"].sum())
    total_orders    = int(f["Order ID"].nunique())
    total_qty       = int(f["Quantity"].sum())
    total_customers = int(f["Customer ID"].nunique())
    avg_discount    = round(f["Discount"].mean() * 100, 1)
    profit_margin   = round(f["Profit"].sum() / f["Sales"].sum() * 100, 1) if f["Sales"].sum() else 0
    loss_orders     = int((f["Profit"] < 0).sum())
    loss_rate       = round(loss_orders / len(f) * 100, 1) if len(f) else 0
    avg_ship_days   = round(f["ShipDays"].mean(), 1)

    cat  = f.groupby("Category")[["Sales","Profit"]].sum().round(2).reset_index()
    q    = f.groupby("Quarter")[["Sales","Profit"]].sum().round(2).reset_index()
    q["Quarter"] = q["Quarter"].astype(str)
    seg  = f.groupby("Segment")["Sales"].sum().round(2).reset_index()
    sub  = f.groupby("Sub-Category")["Profit"].sum().round(2).reset_index().sort_values("Profit", ascending=True)
    ship = f["Ship Mode"].value_counts().reset_index(); ship.columns = ["mode", "count"]
    sts  = f.groupby("State")["Sales"].sum().round(2).reset_index().sort_values("Sales", ascending=False).head(8)
    bk   = f.copy(); bk["db"] = (bk["Discount"] * 10).round() / 10
    disc = bk.groupby("db")["Profit"].mean().round(2).reset_index()
    mon  = f.groupby(f["Order Date"].dt.strftime("%Y-%m"))["Order ID"].count().reset_index(); mon.columns = ["month","count"]
    tc   = f.groupby("Customer Name")["Sales"].sum().round(2).reset_index().sort_values("Sales", ascending=False).head(8)
    reg  = f.groupby("Region")[["Sales","Profit"]].sum().round(2).reset_index()
    worst_sub = sub.iloc[0]["Sub-Category"] if len(sub) else "N/A"
    worst_val = inr(sub.iloc[0]["Profit"]) if len(sub) else 0

    return jsonify({
        "kpis": {
            "total_sales": total_sales, "total_profit": total_profit,
            "total_orders": total_orders, "total_qty": total_qty,
            "total_customers": total_customers, "avg_discount": avg_discount,
            "profit_margin": profit_margin, "loss_orders": loss_orders,
            "loss_rate": loss_rate, "avg_ship_days": avg_ship_days
        },
        "chart_category":  {"labels": cat["Category"].tolist(), "sales": [inr(v) for v in cat["Sales"]], "profit": [inr(v) for v in cat["Profit"]]},
        "chart_trend":     {"labels": q["Quarter"].tolist(), "sales": [inr(v) for v in q["Sales"]], "profit": [inr(v) for v in q["Profit"]]},
        "chart_segment":   {"labels": seg["Segment"].tolist(), "values": [inr(v) for v in seg["Sales"]]},
        "chart_subcat":    {"labels": sub["Sub-Category"].tolist(), "values": [inr(v) for v in sub["Profit"]]},
        "chart_shipmode":  {"labels": ship["mode"].tolist(), "values": ship["count"].tolist()},
        "chart_states":    {"labels": sts["State"].tolist(), "values": [inr(v) for v in sts["Sales"]]},
        "chart_discount":  {"labels": [f"{int(r*100)}%" for r in disc["db"]], "values": [inr(v) for v in disc["Profit"]]},
        "chart_monthly":   {"labels": mon["month"].tolist(), "values": mon["count"].tolist()},
        "chart_customers": {"labels": tc["Customer Name"].tolist(), "values": [inr(v) for v in tc["Sales"]]},
        "chart_region":    {"labels": reg["Region"].tolist(), "sales": [inr(v) for v in reg["Sales"]], "profit": [inr(v) for v in reg["Profit"]]},
        "insights":        {"worst_sub": worst_sub, "worst_val": worst_val, "loss_rate": loss_rate}
    })


# ── API: Analytics table ──────────────────────────────────
@app.route("/analytics-data")
@login_required
def analytics_data():
    category  = request.args.get("category",  "All")
    subcat    = request.args.get("subcat",    "All")
    ship_mode = request.args.get("ship_mode", "All")
    region    = request.args.get("region",    "All")
    state     = request.args.get("state",     "All")
    search    = request.args.get("search",    "").strip().lower()
    page      = int(request.args.get("page", 1))
    per_page  = 20

    f = df.copy()
    if category  != "All": f = f[f["Category"]    == category]
    if subcat    != "All": f = f[f["Sub-Category"] == subcat]
    if ship_mode != "All": f = f[f["Ship Mode"]    == ship_mode]
    if region    != "All": f = f[f["Region"]       == region]
    if state     != "All": f = f[f["State"]        == state]
    if search:
        mask = (
            f["Order ID"].str.lower().str.contains(search, na=False) |
            f["Customer Name"].str.lower().str.contains(search, na=False) |
            f["Product Name"].str.lower().str.contains(search, na=False) |
            f["City"].str.lower().str.contains(search, na=False)
        )
        f = f[mask]

    total  = len(f)
    f_page = f.iloc[(page - 1) * per_page: page * per_page]

    rows = []
    for _, r in f_page.iterrows():
        rows.append({
            "order_id":      r["Order ID"],
            "order_date":    r["Order Date"].strftime("%d %b %Y"),
            "ship_date":     r["Ship Date"].strftime("%d %b %Y"),
            "ship_days":     int(r["ShipDays"]),
            "ship_mode":     r["Ship Mode"],
            "customer_id":   r["Customer ID"],
            "customer_name": r["Customer Name"],
            "segment":       r["Segment"],
            "city":          r["City"],
            "state":         r["State"],
            "postal_code":   str(r["Postal Code"]),
            "region":        r["Region"],
            "category":      r["Category"],
            "sub_category":  r["Sub-Category"],
            "product_name":  r["Product Name"],
            "sales":         inr(r["Sales"]),
            "quantity":      int(r["Quantity"]),
            "discount":      f'{int(r["Discount"] * 100)}%',
            "profit":        inr(r["Profit"]),
        })

    stats = {
        "total_rows":   total,
        "total_sales":  inr(f["Sales"].sum()),
        "total_profit": inr(f["Profit"].sum()),
        "avg_ship_days": round(f["ShipDays"].mean(), 1) if len(f) else 0,
        "loss_count":   int((f["Profit"] < 0).sum()),
    }
    return jsonify({"rows": rows, "total": total, "page": page, "per_page": per_page, "stats": stats})


# ── API: AI Chatbot (server-side proxy) ───────────────────
# Your Anthropic API key stays on the server — never exposed to the browser.
# Set it as an environment variable:  ANTHROPIC_API_KEY=sk-ant-...
@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    import urllib.request
    import urllib.error

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        return jsonify({"error": "ANTHROPIC_API_KEY environment variable not set. See README."}), 503

    data = request.get_json(silent=True)
    if not data or "messages" not in data:
        return jsonify({"error": "Bad request"}), 400

    messages = data["messages"][-20:]  # keep last 20 turns to avoid token overflow

    SYSTEM = """You are Atlas AI, an expert business analyst for the Superstore Intelligence Dashboard.
You have complete knowledge of the dataset:

DATASET OVERVIEW:
- 500 orders · 2014–2017 · United States only
- Total Sales: ₹90.1L (USD $108,557) · Total Profit: ₹2.25L · Profit Margin: 2.5%
- 358 unique customers · 481 unique orders · 1,882 units sold
- Average discount: 15.9% · 19.4% of orders are loss-making

CATEGORIES (Sales → Profit):
- Technology: ₹41.9L → −₹2.85L (LOSS — over-discounted)
- Furniture:  ₹27.7L → ₹1.82L (6.6% margin)
- Office Supplies: ₹20.4L → ₹3.28L (16.1% margin — BEST)

REGIONS:
- East: ₹36.6L sales → −₹83,130 profit (highest revenue, net LOSS)
- West: ₹26.98L → ₹60,263
- South: ₹12.89L → ₹2.14L (16.6% margin — BEST region)
- Central: ₹13.57L → ₹33,073

SEGMENTS:
- Corporate: ₹21.8L → ₹2.75L (12.6% margin — BEST)
- Consumer: ₹43.5L → −₹42K (LOSS despite highest volume)
- Home Office: ₹18.3L → −₹7,700

TOP SUB-CATEGORIES BY PROFIT: Phones ₹1.91L, Paper ₹1.24L, Accessories ₹1.07L
WORST: Machines −₹5.99L, Tables −₹4,557

SHIPPING: Standard Class 57.8%, Second Class 19.6%, First Class 17.2%, Same Day 5.4%
TOP STATES: New York ₹18.6L, California ₹14.0L, Ohio ₹8.6L

All monetary values are in Indian Rupees (₹). 1 USD = 83 INR.
Be concise, analytical, and data-driven. Use bullet points for lists. Bold key numbers with **value**."""

    payload = json.dumps({
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 1024,
        "system": SYSTEM,
        "messages": messages
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type":      "application/json",
            "x-api-key":         api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            reply  = result["content"][0]["text"]
            return jsonify({"reply": reply})
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        return jsonify({"error": f"Anthropic API error {e.code}: {body}"}), 502
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("\n  Atlas of Insights — Superstore Dashboard")
    print("  ─────────────────────────────────────────")
    port = int(os.environ.get("PORT", 5000))
    print(f"  URL:   http://0.0.0.0:{port}")
    print("  Login: admin / atlas2024   or   demo / demo123")
    print()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("  ⚠  AI Chatbot: set ANTHROPIC_API_KEY env var to enable")
    else:
        print("  ✓  AI Chatbot: API key found")
    print()
    app.run(host="0.0.0.0", port=port, debug=False)
