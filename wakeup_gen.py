"""生成 WakeUp 课程表兼容的导入格式"""

import json
import csv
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


def _get_time_range(start_slot: int, end_slot: int) -> tuple[str, str]:
    return SLOT_TIMES[start_slot][0], SLOT_TIMES[end_slot][1]


def generate_wakeup_json(entries: list[CourseEntry], output_path: str = "wakeup.json"):
    """
    生成 WakeUp 课程表的 JSON 格式。

    WakeUp CourseDetailBean 格式:
    {
        "id": 0,
        "courseName": "课程名",
        "day": 1,           // 1=周一 ... 7=周日
        "room": "教室",
        "teacher": "教师",
        "startNode": 1,     // 开始节次 (1-based)
        "endNode": 2,       // 结束节次 (1-based)
        "startWeek": 1,     // 开始周
        "endWeek": 16,      // 结束周
        "type": 0           // 0=每周, 1=单周, 2=双周
    }
    """
    wakeup_list = []
    uid = 0

    for entry in entries:
        if not entry.weeks:
            continue

        # 分析周次模式：连续每周 / 单周 / 双周 / 不规则
        # 先按连续段分组
        segments = _split_week_segments(entry.weeks)

        for start_week, end_week, week_type in segments:
            start_time, end_time = _get_time_range(entry.start_slot, entry.end_slot)
            wakeup_list.append({
                "id": uid,
                "courseName": entry.name,
                "day": entry.day + 1,  # WakeUp 用 1-based (1=周一)
                "room": entry.room,
                "teacher": entry.teacher,
                "startNode": entry.start_slot + 1,  # 1-based
                "endNode": entry.end_slot + 1,       # 1-based
                "startTime": start_time,
                "endTime": end_time,
                "startWeek": start_week,
                "endWeek": end_week,
                "type": week_type,  # 0=每周, 1=单周, 2=双周
            })
            uid += 1

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(wakeup_list, f, ensure_ascii=False, indent=2)

    print(f"已生成 {output_path}，共 {len(wakeup_list)} 条记录")
    return wakeup_list


def _format_weeks_for_wakeup(weeks: list[int]) -> str:
    """
    将周次列表格式化为 WakeUp 的周数字符串。
    例: [1,2,3,4,5,7,8,9,10,11] 且全是单周 → "1-5、7-11 单"
    例: [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16] → "1-16"
    例: [1,3,5,7,9,11] → "1-11 单"
    """
    if not weeks:
        return ""
    sorted_w = sorted(set(weeks))

    # 判断单双周
    all_odd = all(w % 2 == 1 for w in sorted_w)
    all_even = all(w % 2 == 0 for w in sorted_w)

    if all_odd and len(sorted_w) >= 2:
        # 单周：按奇数连续段分组
        segments = _group_consecutive_odd_even(sorted_w, step=2)
        suffix = " 单"
    elif all_even and len(sorted_w) >= 2:
        segments = _group_consecutive_odd_even(sorted_w, step=2)
        suffix = " 双"
    else:
        # 每周：按连续段分组
        segments = _group_consecutive(sorted_w)
        suffix = ""

    parts = []
    for s, e in segments:
        if s == e:
            parts.append(str(s))
        else:
            parts.append(f"{s}-{e}")
    return "、".join(parts) + suffix


def _group_consecutive(nums: list[int]) -> list[tuple[int, int]]:
    """将连续数字分组为 (start, end) 段"""
    segments = []
    start = nums[0]
    prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
        else:
            segments.append((start, prev))
            start = n
            prev = n
    segments.append((start, prev))
    return segments


def _group_consecutive_odd_even(nums: list[int], step: int = 2) -> list[tuple[int, int]]:
    """将单周/双周数字分组为 (start, end) 段"""
    segments = []
    start = nums[0]
    prev = nums[0]
    for n in nums[1:]:
        if n == prev + step:
            prev = n
        else:
            segments.append((start, prev))
            start = n
            prev = n
    segments.append((start, prev))
    return segments


def generate_wakeup_csv(entries: list[CourseEntry], output_path: str = "wakeup.csv"):
    """
    生成 WakeUp 课程表 CSV 导入格式。
    表头固定 7 列: 课程名称, 星期, 开始节数, 结束节数, 老师, 地点, 周数
    各列不能为空，没有的填"无"。
    """
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["课程名称", "星期", "开始节数", "结束节数", "老师", "地点", "周数"])
        for entry in entries:
            if not entry.weeks:
                continue
            week_str = _format_weeks_for_wakeup(entry.weeks)
            writer.writerow([
                entry.name or "无",
                entry.day + 1,
                entry.start_slot + 1,
                entry.end_slot + 1,
                entry.teacher or "无",
                entry.room or "无",
                week_str,
            ])
    print(f"已生成 {output_path}")


def generate_wakeup_xlsx(entries: list[CourseEntry], output_path: str = "wakeup.xlsx"):
    """生成 WakeUp 课程表 Excel 导入格式（与 CSV 相同的 7 列格式）"""
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "课表"
    headers = ["课程名称", "星期", "开始节数", "结束节数", "老师", "地点", "周数"]
    ws.append(headers)

    for entry in entries:
        if not entry.weeks:
            continue
        week_str = _format_weeks_for_wakeup(entry.weeks)
        ws.append([
            entry.name or "无",
            entry.day + 1,
            entry.start_slot + 1,
            entry.end_slot + 1,
            entry.teacher or "无",
            entry.room or "无",
            week_str,
        ])

    wb.save(output_path)
    print(f"已生成 {output_path}")


def generate_csv(entries: list[CourseEntry], output_path: str = "schedule.csv"):
    """生成 CSV 格式，方便手动导入或查看"""
    day_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["课程名", "教师", "星期", "开始节次", "结束节次", "开始时间", "结束时间", "教室", "开始周", "结束周"])
        for entry in entries:
            if not entry.weeks:
                continue
            start_time, end_time = _get_time_range(entry.start_slot, entry.end_slot)
            writer.writerow([
                entry.name,
                entry.teacher,
                day_names[entry.day],
                entry.start_slot + 1,
                entry.end_slot + 1,
                start_time,
                end_time,
                entry.room,
                min(entry.weeks),
                max(entry.weeks),
            ])
    print(f"已生成 {output_path}")


def _split_week_segments(weeks: list[int]) -> list[tuple[int, int, int]]:
    """
    将周次列表拆分为 (start_week, end_week, type) 段。
    type: 0=每周, 1=单周, 2=双周
    """
    if not weeks:
        return []

    # 简单情况：连续每周
    start, end = min(weeks), max(weeks)
    expected_all = set(range(start, end + 1))
    actual = set(weeks)

    if actual == expected_all:
        return [(start, end, 0)]

    # 检查是否全是单周或双周
    odd_weeks = sorted(w for w in weeks if w % 2 == 1)
    even_weeks = sorted(w for w in weeks if w % 2 == 0)

    if weeks == odd_weeks and len(odd_weeks) >= 2:
        return [(odd_weeks[0], odd_weeks[-1], 1)]
    if weeks == even_weeks and len(even_weeks) >= 2:
        return [(even_weeks[0], even_weeks[-1], 2)]

    # 不规则：按连续段拆分
    segments = []
    sorted_weeks = sorted(weeks)
    seg_start = sorted_weeks[0]
    prev = sorted_weeks[0]
    for w in sorted_weeks[1:]:
        if w == prev + 1:
            prev = w
        else:
            segments.append((seg_start, prev, 0))
            seg_start = w
            prev = w
    segments.append((seg_start, prev, 0))
    return segments
