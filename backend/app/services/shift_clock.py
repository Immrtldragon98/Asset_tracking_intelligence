from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
SHIFT_HOURS = {"A": (6,14), "B": (14,22), "C": (22,6), "G": (9,18)}

def shift_windows(at: datetime):
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")
    local = at.astimezone(IST)
    result = []
    for code,(start_hour,end_hour) in SHIFT_HOURS.items():
        day = local.date()
        if end_hour < start_hour and local.hour < end_hour:
            day -= timedelta(days=1)
        start = datetime.combine(day,time(start_hour),IST)
        end = datetime.combine(day + timedelta(days=int(end_hour < start_hour)),time(end_hour),IST)
        if start <= local < end:
            result.append({"shift":code,"shift_date":day.isoformat(),"start_at":start,"end_at":end})
    return result
