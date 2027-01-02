from datetime import datetime
from typing import Any, List, Mapping, Union

from models.const import CAL_PER_HOUR
from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    CaloriesResponse,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    NoticeRecord,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)
from models.enums import ActivityLevel, Gender, Period

Number = Union[int, float]


def create_log_request(payload: Mapping[str, Any]) -> LogRequest:
    return LogRequest(type=payload.get("type"), minutes=payload.get("minutes"))


def create_activity_request(payload: Mapping[str, Any]) -> ActivityRequest:
    return ActivityRequest(
        name=payload.get("name"),
        calories_per_60_min=payload.get(CAL_PER_HOUR),
    )


def create_period_request(period: str) -> PeriodRequest:
    return PeriodRequest(period=Period(period))


def create_user_request(
    age: Number,
    gender: str,
    weight_kg: Number,
    height_cm: Number,
    goal: str,
) -> UserRequest:
    return UserRequest(
        age=age,
        gender=Gender(gender),
        weight_kg=weight_kg,
        height_cm=height_cm,
        goal=goal,
    )


def create_log_row(activity_type: str, minutes: Number, logged_at: str) -> LogRow:
    return LogRow(type=activity_type, minutes=minutes, logged_at=logged_at)


def create_log_records(records: List[Mapping[str, Any]]) -> List[LogRow]:
    return [
        create_log_row(
            activity_type=record["type"],
            minutes=record["minutes"],
            logged_at=record["logged_at"],
        )
        for record in records
    ]


def create_activity_record(name: str, calories_per_60_min: Number) -> ActivityRecord:
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_records(
    records: List[Mapping[str, Any]],
) -> List[ActivityRecord]:
    return [
        create_activity_record(
            name=record["name"],
            calories_per_60_min=record[CAL_PER_HOUR],
        )
        for record in records
    ]


def create_notice_records(records: List[Mapping[str, Any]]) -> List[NoticeRecord]:
    notices = []
    for record in records:
        if record.get("event") == "weekly_goal_reached":
            notices.append(
                WeeklyGoalReached(
                    event="weekly_goal_reached",
                    calories=record["calories"],
                    goal=record["goal"],
                    at=record["at"],
                )
            )
        else:
            notices.append(
                ActivityLogged(
                    event="activity_logged",
                    type=record["type"],
                    minutes=record["minutes"],
                    calories=record["calories"],
                    at=record["at"],
                )
            )
    return notices


def create_user_records(record: Mapping[str, Any]) -> List[UserRecord]:
    return [
        UserRecord(
            age=record["age"],
            gender=Gender(record["gender"]),
            weight_kg=record["weight_kg"],
            height_cm=record["height_cm"],
            goal=record["goal"],
        )
    ]


def create_activity_logged(
    activity_type: str, minutes: Number, calories: int, at: str
) -> ActivityLogged:
    return ActivityLogged(
        event="activity_logged",
        type=activity_type,
        minutes=minutes,
        calories=calories,
        at=at,
    )


def create_weekly_goal_reached(calories: int, at: str) -> WeeklyGoalReached:
    return WeeklyGoalReached(
        event="weekly_goal_reached", calories=calories, goal=500, at=at
    )


def create_log_response(
    log: LogRow, calories: int, weekly_calories: int, weekly_goal: int
) -> LogResponse:
    return LogResponse(
        type=log.type,
        minutes=log.minutes,
        calories=calories,
        logged_at=log.logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=weekly_goal,
        goal_reached=weekly_calories >= weekly_goal,
    )


def create_activity_response(activity: ActivityRecord) -> ActivityResponse:
    return ActivityResponse(
        name=activity.name,
        calories_per_60_min=activity.calories_per_60_min,
    )


def create_calories_log(log: LogRow, calories: int) -> CaloriesLog:
    return CaloriesLog(
        type=log.type,
        minutes=log.minutes,
        logged_at=log.logged_at,
        calories=calories,
    )


def create_calories_response(
    period: Period,
    start: datetime,
    end: datetime,
    total_calories: int,
    logs: List[CaloriesLog],
) -> CaloriesResponse:
    return CaloriesResponse(
        period=period,
        window_from=start.strftime("%Y-%m-%dT%H:%M:%S"),
        to=end.strftime("%Y-%m-%dT%H:%M:%S"),
        total_calories=total_calories,
        count=len(logs),
        logs=logs,
    )


def create_user_profile_response(user: UserRequest) -> UserProfileResponse:
    return UserProfileResponse(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        goal=user.goal,
    )


def create_targets_response(
    period: Period,
    calories_burned: int,
    weekly_calories: int,
    activity_level: ActivityLevel,
    activity: str,
    payload: Mapping[str, Any],
) -> TargetsResponse:
    return TargetsResponse(
        period=period,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=activity_level,
        activity=activity,
        daily_targets=payload.get("daily_targets"),
        bmr=payload.get("bmr"),
        tdee=payload.get("tdee"),
    )


def create_request_stats_response(requests: Any) -> RequestStatsResponse:
    return RequestStatsResponse(
        count=requests.count,
        last_path=requests.last_path,
        last_seconds=requests.last_seconds,
    )


def create_error(message: str) -> ErrorResponse:
    return ErrorResponse(error=message)


def create_macros_query(user: UserRecord, activity: str) -> MacrosQuery:
    return MacrosQuery(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        activity=activity,
        goal=user.goal,
    )


def burned_calories(calories_per_60_min: Number, minutes: Number) -> int:
    return int(round(calories_per_60_min * minutes / 60))
