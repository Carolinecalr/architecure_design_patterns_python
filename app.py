import json
import urllib.parse
import urllib.request
from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from builders.calories_response import CaloriesResponseBuilder
from decorators.request_log import request_log
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_records,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_error,
    create_log_records,
    create_log_request,
    create_log_response,
    create_log_row,
    create_macros_query,
    create_notice_records,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_records,
    create_user_request,
    create_weekly_goal_reached,
)
from models.const import (
    ACTIVITY_FOR_API,
    LIFESTYLE_ACTIVITY,
    MIN_CAL_PER_WEEK,
)
from models.enums import ActivityLevel, Period
from singleton.requests import Requests

app = Flask(__name__)


def _error(message, status=400):
    return jsonify(asdict(create_error(message))), status


def _read_json(path):
    with open(path, "r") as source:
        return json.load(source)


def _write_json(path, records):
    with open(path, "w") as target:
        target.write(json.dumps(records, indent=2))


def _period_start(period, now):
    duration = {
        Period.DAY: timedelta(days=1),
        Period.WEEK: timedelta(days=7),
        Period.MONTH: timedelta(days=30),
    }[period]
    return now - duration


def _find_activity(activities, activity_type):
    return next(
        (activity for activity in activities if activity.name == activity_type), None
    )


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object")

    incoming = create_log_request(body)
    if incoming.type is None or incoming.minutes is None:
        return _error("type and minutes are required")

    try:
        minutes = float(incoming.minutes)
    except (TypeError, ValueError):
        return _error("minutes must be a number")

    if minutes <= 0:
        return _error("minutes must be greater than 0")

    if minutes == int(minutes):
        minutes = int(minutes)

    activities = create_activity_records(_read_json("data/activities.json"))
    activity = _find_activity(activities, incoming.type)
    if activity is None:
        return _error("unknown activity")

    calories = burned_calories(activity.calories_per_60_min, minutes)

    try:
        logs = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        logs = []

    logged_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    entry = create_log_row(incoming.type, minutes, logged_at)
    logs.append(entry)
    _write_json("data/logs.json", [asdict(row) for row in logs])

    print("saved", entry, "burned", calories)

    now = datetime.now()
    week_start = now - timedelta(days=7)
    week_total = 0
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < week_start or when > now:
            continue
        activity = _find_activity(activities, item.type)
        if activity is None:
            continue
        week_total += burned_calories(activity.calories_per_60_min, float(item.minutes))

    try:
        notices = create_notice_records(_read_json("data/notices.json"))
    except Exception as err:
        print("could not read notices", err)
        notices = []

    notices.append(
        create_activity_logged(
            activity_type=entry.type,
            minutes=entry.minutes,
            calories=calories,
            at=entry.logged_at,
        )
    )
    if week_total >= 500:
        notices.append(create_weekly_goal_reached(week_total, entry.logged_at))
        print("weekly goal reached", week_total)

    _write_json("data/notices.json", [asdict(notice) for notice in notices])
    response = create_log_response(entry, calories, week_total, 500)
    return jsonify(asdict(response)), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    try:
        logs = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        logs = []

    if len(logs) == 0:
        return _error("nothing to undo")

    removed = logs.pop()
    _write_json("data/logs.json", [asdict(row) for row in logs])
    print("undid", removed)
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    try:
        notices = create_notice_records(_read_json("data/notices.json"))
    except Exception as err:
        print("could not read notices", err)
        notices = []
    return jsonify([asdict(notice) for notice in notices])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    requests = Requests.get_instance()
    print("got a stats request")
    response = create_request_stats_response(requests)
    return jsonify(asdict(response))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities = create_activity_records(_read_json("data/activities.json"))
    return jsonify(
        [asdict(create_activity_response(activity)) for activity in activities]
    )


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object")

    incoming = create_activity_request(body)
    name = incoming.name
    calories_per_60_min = incoming.calories_per_60_min
    if name is None or calories_per_60_min is None:
        return _error("name and calories_per_60_min are required")

    if not isinstance(name, str) or name.strip() == "":
        return _error("name must be a non-empty string")

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return _error("calories_per_60_min must be a number")

    if calories_per_60_min <= 0:
        return _error("calories_per_60_min must be greater than 0")

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    activities = create_activity_records(_read_json("data/activities.json"))
    if any(activity.name == name for activity in activities):
        return _error("activity already exists")

    activity = create_activity_record(name, calories_per_60_min)
    activities.append(activity)
    _write_json("data/activities.json", [asdict(row) for row in activities])

    print("saved activity", activity)
    response = create_activity_response(activity)
    return jsonify(asdict(response)), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    print("got a calories request", request.args)
    try:
        incoming = create_period_request(request.args.get("period"))
    except ValueError:
        return _error("period must be day, week or month")

    now = datetime.now()
    start = _period_start(incoming.period, now)

    try:
        logs = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        logs = []

    activities = create_activity_records(_read_json("data/activities.json"))
    total = 0
    matched = []
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activity = _find_activity(activities, item.type)
        if activity is None:
            print("skipping unknown activity", item.type)
            continue

        burned = burned_calories(activity.calories_per_60_min, float(item.minutes))
        total += burned
        matched.append(create_calories_log(item, burned))

    builder = CaloriesResponseBuilder()
    builder.set_window(incoming.period, start, now)
    builder.add_totals(total, len(matched))
    builder.add_logs(matched)
    return jsonify(builder.get_result().to_dict())


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    print("got a save user request", request.args)
    raw_values = {
        "age": request.args.get("age"),
        "gender": request.args.get("gender"),
        "weight_kg": request.args.get("weight_kg"),
        "height_cm": request.args.get("height_cm"),
        "goal": request.args.get("goal"),
    }

    if any(value is None for value in raw_values.values()):
        return _error("age, gender, weight_kg, height_cm and goal are required")

    try:
        age = float(raw_values["age"])
        weight_kg = float(raw_values["weight_kg"])
        height_cm = float(raw_values["height_cm"])
    except (TypeError, ValueError):
        return _error("age, weight_kg and height_cm must be numbers")

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return _error("age, weight_kg and height_cm must be greater than 0")

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = raw_values["gender"].strip().lower()
    goal = raw_values["goal"].strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return _error("goal must be lose, maintain or gain")

    try:
        incoming = create_user_request(age, gender, weight_kg, height_cm, goal)
    except ValueError:
        return _error("gender must be male or female")
    response = create_user_profile_response(incoming)
    profile = asdict(response)
    _write_json("data/user.json", profile)

    print("saved user", profile)
    return jsonify(profile), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    print("got a targets request", request.args)
    try:
        incoming = create_period_request(request.args.get("period"))
    except ValueError:
        return _error("period must be day, week or month")

    now = datetime.now()
    start = _period_start(incoming.period, now)

    try:
        saved_user = _read_json("data/user.json")
    except Exception as err:
        print("could not read user", err)
        return _error("user is not saved")

    required_fields = ("age", "gender", "weight_kg", "height_cm", "goal")
    if any(field not in saved_user for field in required_fields):
        return _error("saved user is missing details")

    try:
        user = create_user_records(saved_user)[0]
    except (TypeError, ValueError):
        return _error("saved user gender is not supported")

    try:
        logs = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        logs = []

    activities = create_activity_records(_read_json("data/activities.json"))
    total = 0
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activity = _find_activity(activities, item.type)
        if activity is None:
            print("skipping unknown activity", item.type)
            continue

        total += burned_calories(activity.calories_per_60_min, float(item.minutes))

    if incoming.period == Period.DAY:
        weekly_calories = total * 7
    elif incoming.period == Period.WEEK:
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    level = ActivityLevel.NOT_ACTIVE
    for candidate in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[candidate][user.gender]
        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            level = candidate

    api_activity = ACTIVITY_FOR_API[level]
    macros_query = create_macros_query(user, api_activity)
    query_values = asdict(macros_query)
    query_values["gender"] = macros_query.gender.value
    query = urllib.parse.urlencode(query_values)
    url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
    print("calling", url)

    try:
        outgoing = urllib.request.Request(
            url, headers={"User-Agent": "calorie-lab/1.0"}
        )
        remote = urllib.request.urlopen(outgoing, timeout=10)
        payload = json.loads(remote.read().decode())
        remote.close()
    except Exception as err:
        print("macros api failed", err)
        return _error("could not load daily targets", 502)

    response = create_targets_response(
        period=incoming.period,
        calories_burned=total,
        weekly_calories=weekly_calories,
        activity_level=level,
        activity=api_activity,
        payload=payload,
    )
    result = asdict(response)
    result["period"] = incoming.period.value
    result["activity_level"] = level.value.replace("_", " ")
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
