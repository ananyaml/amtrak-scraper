from alerts.models import get_alerts_where, set_alert_tracked
from alerts.logic import check_alerts
from db.models import get_trip_info
from scraper.scrape import scrape_amtrak
from datetime import datetime

# run scheduler for all tracked trips
def scrape_tracked_trips():
    alerts = get_alerts_where(is_tracked=1)
    for alert in alerts:
        user_id = alert["user_id"]
        trip_id = alert["trip_id"]
        target_price = alert["target_price"]
        trip = get_trip_info(trip_id)

        depart_date = datetime.strptime(trip["depart_date"], "%m/%d/%Y")
        if depart_date < datetime.now():
            # mark departed trips as not tracked
            set_alert_tracked(user_id, trip_id, is_tracked=0)
            continue
    
        fares = scrape_amtrak(trip["from_station"], trip["to_station"], trip["depart_date"], trip_id)
        if not fares: 
            continue

        check_alerts(trip_id, fares)


