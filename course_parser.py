"""解析 EAMS 课表 HTML 中的 TaskActivity JS 数据"""

import re
from dataclasses import dataclass, field


@dataclass
class CourseEntry:
    name: str
    teacher: str
    room: str
    weeks: list[int] = field(default_factory=list)
    day: int = 0          # 星期几 (0=周一 ... 6=周日)
    start_slot: int = 0   # 开始节次 (0-based)
    end_slot: int = 0     # 结束节次 (0-based, inclusive)


def parse_activities(html: str) -> list[CourseEntry]:
    """
    解析课表 HTML，从 vaildWeeks 字段提取周次信息。
    只需请求一次即可获取全部周次数据。
    """
    entries: list[CourseEntry] = []
    blocks = re.split(r'activity\s*=\s*new\s+TaskActivity\s*\(', html)

    for i, block in enumerate(blocks[1:], start=1):
        paren_match = re.match(r'(.*?)\)\s*;', block, re.DOTALL)
        if not paren_match:
            continue
        args_str = paren_match.group(1)

        # 提取引号内的字符串参数
        quoted = re.findall(r'"([^"]*)"', args_str)
        if len(quoted) < 5:
            continue

        name_raw = quoted[1]
        name = re.sub(r'\([^)]*\)\s*$', '', name_raw).strip()
        room = quoted[3]
        valid_weeks_str = quoted[4]

        # vaildWeeks: "01111111111111111000..." 第 i 位为 '1' 表示第 i 周有课
        weeks = [i for i, ch in enumerate(valid_weeks_str) if ch == '1']

        # 从前一个 block 提取教师名
        prev_block = blocks[i - 1]
        teacher_assigns = re.findall(
            r'actTeachers\s*=\s*\[(.*?)\]', prev_block, re.DOTALL
        )
        teacher = ""
        if teacher_assigns:
            names = re.findall(r'name:"([^"]*)"', teacher_assigns[-1])
            teacher = ",".join(names)

        # 提取 index = day*unitCount+slot
        rest = block[paren_match.end():]
        indices = re.findall(
            r'index\s*=\s*(\d+)\s*\*\s*unitCount\s*\+\s*(\d+)', rest
        )
        if not indices:
            continue

        eams_day = int(indices[0][0])
        slots = sorted(set(int(s) for _, s in indices))

        entries.append(CourseEntry(
            name=name,
            teacher=teacher,
            room=room,
            weeks=weeks,
            day=eams_day,
            start_slot=slots[0],
            end_slot=slots[-1],
        ))

    return entries
