"""حد يومي مشترك لكل زوار الموقع (يحمي الحد المجاني لـ Gemini).

حد الجلسة (5 محاولات) يقدر أي أحد يتجاوزه بتحديث الصفحة، لكن هذا العداد
واحد للسيرفر كله: يتصفّر كل يوم جديد.
ملاحظة: يتصفّر أيضًا إذا أعيد تشغيل التطبيق على السيرفر، وهذا مقبول لمشروع مجاني.
"""

import threading
from collections.abc import Callable
from datetime import date


class DailyQuota:
    def __init__(self, limit: int, today: Callable[[], date] = date.today):
        self.limit = limit
        self._today = today
        self._day = today()
        self._used = 0
        self._lock = threading.Lock()  # أكثر من زائر في نفس اللحظة

    def _roll_day(self) -> None:
        if self._today() != self._day:
            self._day, self._used = self._today(), 0

    def try_consume(self) -> bool:
        """يحجز محاولة واحدة. يرجع False إذا خلص حد اليوم."""
        with self._lock:
            self._roll_day()
            if self._used >= self.limit:
                return False
            self._used += 1
            return True

    def remaining(self) -> int:
        with self._lock:
            self._roll_day()
            return max(self.limit - self._used, 0)
