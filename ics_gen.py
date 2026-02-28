"""生成 .ics 日历文件 — 手写格式确保 iOS 兼容"""

import uuid
from datetime import datetime, timedelta
from course_parser import CourseEntry

# 节次 → (开始时间, 结束时间)，0-based slot
SLOT_TIMES = {
    0: ("08:00", "08:45"),
    1: ("08:50", "09:30"),
    2: ("09:45", "10:30"),
    3: ("10:35", "11:15"),
    4: ("11:25", "12:10"),
    5: ("13:00", "13:45"),
    6: ("13:50", "14:30"),
    7: ("14:45", "15:30"),
    8: ("15:35", "16:15"),
    9: ("16:25", "17:10"),
    10: ("18:00", "18:45"),
    11: ("18:50", "19:30"),
    12: ("19:40", "20:25"),
    13: ("20:30", "21:10"),
}

SLOT_RANGES = {
    (0, 1): ("08:00", "09:30"),
    (2, 3): ("09:45", "11:15"),
    (4, 4): ("11:25", "12:10"),
    (5, 6): ("13:00", "14:30"),
    (7, 8): ("14:45", "16:15"),
    (9, 9): ("16:25", "17:10"),
    (10, 11): ("18:00", "19:30"),
    (12, 13): ("19:40", "21:10"),
}


def _get_time_range(start_slot: int, end_slot: int) -> tuple[str, str]:
    key = (start_slot, end_slot)
    if key in SLOT_RANGES:
        return SLOT_RANGES[key]
    return SLOT_TIMES[start_slot][0], SLOT_TIMES[end_slot][1]


def _ics_escape(text: str) -> str:
    """转义 iCalendar 文本中的特殊字符"""
    return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def generate_ics(
    entries: list[CourseEntry],
    semester_start: datetime,
    output_path: str = "schedule.ics",
):
    now = datetime.now().strftime("%Y%m%dT%H%M%S")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//SHNU Course Schedule//CN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:SHNU 课表",
        "X-WR-TIMEZONE:Asia/Shanghai",
        # VTIMEZONE 定义
        "BEGIN:VTIMEZONE",
        "TZID:Asia/Shanghai",
        "BEGIN:STANDARD",
        "DTSTART:19700101T000000",
        "TZOFFSETFROM:+0800",
        "TZOFFSETTO:+0800",
        "TZNAME:CST",
        "END:STANDARD",
        "END:VTIMEZONE",
    ]

    event_count = 0
    for entry in entries:
        for week in entry.weeks:
            if week < 1:
                continue
            date = semester_start + timedelta(weeks=week - 1, days=entry.day)
            start_str, end_str = _get_time_range(entry.start_slot, entry.end_slot)
            sh, sm = map(int, start_str.split(":"))
            eh, em = map(int, end_str.split(":"))

            dt_s = date.replace(hour=sh, minute=sm).strftime("%Y%m%dT%H%M%S")
            dt_e = date.replace(hour=eh, minute=em).strftime("%Y%m%dT%H%M%S")
            uid = f"{uuid.uuid4()}@shnu.schedule"

            lines.append("BEGIN:VEVENT")
            lines.append(f"UID:{uid}")
            lines.append(f"DTSTAMP:{now}")
            lines.append(f"DTSTART;TZID=Asia/Shanghai:{dt_s}")
            lines.append(f"DTEND;TZID=Asia/Shanghai:{dt_e}")
            lines.append(f"SUMMARY:{_ics_escape(entry.name)}")
            lines.append(f"LOCATION:{_ics_escape(entry.room)}")
            lines.append(f"DESCRIPTION:教师: {_ics_escape(entry.teacher)}")
            lines.append("BEGIN:VALARM")
            lines.append("ACTION:DISPLAY")
            lines.append(f"DESCRIPTION:{_ics_escape(entry.name)} 即将开始")
            lines.append("TRIGGER:-PT15M")
            lines.append("END:VALARM")
            lines.append("END:VEVENT")
            event_count += 1

    lines.append("END:VCALENDAR")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\r\n".join(lines) + "\r\n")

    print(f"已生成 {output_path}，共 {event_count} 个事件")
