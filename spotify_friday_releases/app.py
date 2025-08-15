from flask import Flask, render_template, request
import pandas as pd
from datetime import datetime, timedelta
import webbrowser
import threading

app = Flask(__name__)

def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")

@app.route("/")
def index():
    filter_option = request.args.get("filter", "this_week")

    try:
        df = pd.read_csv("all_releases.csv")
    except FileNotFoundError:
        return "<h1>❌ Error: all_releases.csv not found</h1>"

    df['drop_week'] = pd.to_datetime(df['drop_week'], errors='coerce')

    today = datetime.today()
    days_since_friday = (today.weekday() - 4) % 7
    most_recent_friday = today - timedelta(days=days_since_friday)
    most_recent_friday = most_recent_friday.replace(hour=0, minute=0, second=0, microsecond=0)

    if filter_option == "past":
        data = df[df['drop_week'].dt.date < most_recent_friday.date()]
    elif filter_option == "all":
        data = df
    else:
        data = df[(df['drop_week'].dt.date >= most_recent_friday.date()) &
                  (df['drop_week'].dt.date <= today.date())]

    return render_template("index.html",
                           releases=data.to_dict(orient="records"),
                           current_filter=filter_option)

if __name__ == "__main__":
    print("✅ Flask server starting on http://127.0.0.1:5000")
    threading.Timer(1.0, open_browser).start()
    app.run(debug=True, use_reloader=True)
