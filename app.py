from flask import Flask, request, render_template
from alerts.filter import filter_fares
from config import DB_PATH
from scraper.scrape import scrape_amtrak
from db.schema import init_db
from db.models import insert_trip
from db.users import create_user, get_user_email
from alerts.models import create_alert, set_alert_tracked
from apscheduler.schedulers.background import BackgroundScheduler
from scheduler import scrape_tracked_trips

app = Flask(__name__)
init_db()

scheduler = BackgroundScheduler()
scheduler.add_job(func=scrape_tracked_trips, trigger="interval", hours=2)
scheduler.start()

@app.route("/")
def home():
    return render_template("input.html")

@app.route("/scrape", methods=["POST"])
def run_scrape():
    email = request.form["email"]
    from_station = request.form["from_station"]
    to_station = request.form["to_station"]
    depart_date = request.form["depart_date"]
    seat_class = request.form["seat_class"]
    target_price = float(request.form["target_price"])

    user_id = create_user(email, seat_class, target_price)
    trip_id = insert_trip(from_station, to_station, depart_date)
    create_alert(user_id, trip_id, target_price, is_tracked=False)

    # run scraper and check for valid fares
    fares = scrape_amtrak(from_station, to_station, depart_date, trip_id)
    
    # scraper not working
    if not fares: 
        return render_template("error.html")
    
    # fares exist, filter by user preferences 
    matches = filter_fares(fares, seat_class, target_price)

    # return valid fares if available, else prompt to track trip for future price drops
    if matches: 
        return render_template("results.html", fares=matches, trip_id=trip_id, target_price=target_price, seat_class=seat_class, email=email)
    else:
        return render_template("track.html", trip_id=trip_id, target_price=target_price, seat_class=seat_class, email=email)
    
@app.route("/track", methods=["POST"])
def track_trip():
    trip_id = request.form["trip_id"]
    target_price = float(request.form["target_price"])
    seat_class = request.form["seat_class"]
    email = request.form["email"]

    user_id = get_user_email(email)
    set_alert_tracked(user_id, trip_id)
    return render_template("confirm_tracking.html", trip_id=trip_id, target_price=target_price, seat_class=seat_class)


if __name__ == "__main__":
    app.run(debug=True)
