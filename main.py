"""SHNU 课表抓取 → 多格式导出"""

import sys
import warnings
from datetime import datetime

from eams_client import EamsClient
from course_parser import parse_activities, CourseEntry
from ics_gen import generate_ics
from wakeup_gen import generate_wakeup_json, generate_wakeup_csv, generate_csv

warnings.filterwarnings("ignore", message="Unverified HTTPS request")


def main():
    print("=" * 40)
    print("  SHNU 课表 → iCalendar (.ics) 工具")
    print("=" * 40)

    now = datetime.now()
    if now.month >= 8:
        default_hint = f"如 {now.year}-09-01"
    else:
        default_hint = f"如 {now.year}-03-01"

    start_date_str = input(f"学期第一周周一日期 ({default_hint}): ").strip()

    try:
        semester_start = datetime.strptime(start_date_str, "%Y-%m-%d")
    except ValueError:
        print("日期格式错误，请使用 YYYY-MM-DD 格式")
        sys.exit(1)

    # 1. 浏览器登录
    client = EamsClient()
    try:
        client.login()
    except RuntimeError as e:
        print(f"错误: {e}")
        sys.exit(1)

    # 2. 获取 ids 和自动检测 semester.id
    try:
        ids = client.get_ids()
        print(f"学生 ids: {ids}")
    except RuntimeError as e:
        print(f"错误: {e}")
        sys.exit(1)

    semester_id = client._semester_id

    # 3. 逐周抓取课表
    total_weeks = 18
    all_entries: list[CourseEntry] = []
    seen_keys: set[tuple] = set()

    for w in range(1, total_weeks + 1):
        print(f"  正在抓取第 {w}/{total_weeks} 周...", end="\r")
        html = client.fetch_week(ids, semester_id, w)
        week_entries = parse_activities(html)
        new_count = 0
        for e in week_entries:
            key = (e.name, e.teacher, e.room, e.day, e.start_slot, e.end_slot)
            if key not in seen_keys:
                seen_keys.add(key)
                all_entries.append(e)
                new_count += 1
        if new_count > 0:
            print(f"  第 {w} 周: 新增 {new_count} 门课")
    print(f"  已抓取 {total_weeks} 周课表                ")

    entries = all_entries
    print(f"共解析到 {len(entries)} 门课程")

    if not entries:
        print("未找到任何课程数据")
        sys.exit(1)

    # 打印课程概览
    day_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    for e in entries:
        week_range = f"{min(e.weeks)}-{max(e.weeks)}" if e.weeks else "?"
        print(f"  {e.name} | {e.teacher} | {day_names[e.day]} "
              f"第{e.start_slot+1}-{e.end_slot+1}节 | {e.room} | 第{week_range}周")

    # 4. 生成所有格式
    print("\n--- 生成导出文件 ---")
    generate_ics(entries, semester_start, "schedule.ics")
    generate_wakeup_json(entries, "wakeup.json")
    generate_wakeup_csv(entries, "wakeup.csv")
    generate_csv(entries, "schedule.csv")
    print("\n完成！可用文件：")
    print("  schedule.ics       → Apple/Google 日历导入")
    print("  wakeup.json        → WakeUp 课程表 JSON")
    print("  wakeup.csv         → WakeUp 课程表 CSV 导入")
    print("  schedule.csv       → Excel/手动查看")

    client.close()


if __name__ == "__main__":
    main()
