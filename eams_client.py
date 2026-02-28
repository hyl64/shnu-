"""EAMS 教务系统登录与课表请求封装 — 全程浏览器版"""

import re
import time
from selenium import webdriver

BASE_URL = "https://course.shnu.edu.cn/eams"


class EamsClient:
    def __init__(self):
        self._driver = None

    def login(self):
        """打开浏览器让用户自行登录，浏览器保持打开供后续请求使用"""
        opts = webdriver.ChromeOptions()
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])

        print("正在打开浏览器，请在页面中完成登录（扫码/账号密码均可）...")
        self._driver = webdriver.Chrome(options=opts)
        self._driver.get(f"{BASE_URL}/login.action")

        while True:
            time.sleep(1)
            try:
                url = self._driver.current_url
            except Exception:
                raise RuntimeError("浏览器被关闭，登录中断")
            if "eams" in url and "login" not in url:
                break

        print("登录成功！浏览器保持打开中。")

    def close(self):
        """关闭浏览器"""
        if self._driver:
            self._driver.quit()
            self._driver = None
            print("浏览器已关闭。")

    def get_ids(self) -> str:
        """从 courseTableForStd.action 页面提取学生 ids 和 semester.id"""
        self._driver.get(f"{BASE_URL}/courseTableForStd.action")
        time.sleep(2)
        html = self._driver.page_source
        match = re.search(
            r'bg\.form\.addInput\(form,\s*"ids"\s*,\s*"(\d+)"\)', html
        )
        if not match:
            raise RuntimeError("无法提取 ids 参数，可能未登录或页面结构变化")

        # 同时提取实际的 semester.id
        sem_match = re.search(r'name="semester\.id"\s+value="(\d+)"', html)
        if sem_match:
            self._semester_id = sem_match.group(1)
            print(f"  检测到当前学期 semester.id={self._semester_id}")

        return match.group(1)

    def fetch_week(self, ids: str, semester_id: str, week: int) -> str:
        """在浏览器课表页面中切换周数下拉框，获取刷新后的课表"""
        # 用 JS 修改下拉框并触发页面内置的 searchTable()
        js = f"""
        var sel = document.getElementById('startWeek');
        if (sel) {{
            sel.value = '{week}';
            if (typeof searchTable === 'function') {{
                searchTable();
            }}
        }}
        """
        self._driver.execute_script(js)
        time.sleep(1)
        # 课表内容在 iframe 或内嵌区域，取整个页面源码
        return self._driver.page_source
