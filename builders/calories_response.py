from datetime import datetime
from typing import List, Optional

from models.data import CaloriesLog, CaloriesResponse
from models.enums import Period


class CaloriesResponseBuilder:
    def __init__(self):
        self._period: Optional[Period] = None
        self._window_from: Optional[str] = None
        self._to: Optional[str] = None
        self._total_calories: Optional[int] = None
        self._count: Optional[int] = None
        self._logs: Optional[List[CaloriesLog]] = None

    def set_window(self, period: Period, start: datetime, end: datetime):
        self._period = period
        self._window_from = start.strftime("%Y-%m-%dT%H:%M:%S")
        self._to = end.strftime("%Y-%m-%dT%H:%M:%S")

    def add_totals(self, total_calories: int, count: int):
        self._total_calories = total_calories
        self._count = count

    def add_logs(self, logs: List[CaloriesLog]):
        self._logs = list(logs)

    def get_result(self) -> CaloriesResponse:
        return CaloriesResponse(
            period=self._period,
            window_from=self._window_from,
            to=self._to,
            total_calories=self._total_calories,
            count=self._count,
            logs=self._logs,
        )
