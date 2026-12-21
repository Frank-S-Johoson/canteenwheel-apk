# -*- coding: utf-8 -*-
"""
storage.py —— 本地持久化（JSON 文件，离线，无网络）

保存内容：
  - 各窗口的收藏状态、便签 memo、备注菜品 note_dishes
  - 用户自定义新增的菜品
  - 当前抽取模式、背景图片路径等设置

存储路径：App.get_running_app().user_data_dir 下的 state.json
（安卓上为应用私有目录，卸载应用才清除，符合"本地持久化"要求）
"""

import json
import os
from core.models import Dish, CafeWindow


STATE_FILE = "state.json"


class Storage:
    """负责把可变状态序列化到 JSON，并从 JSON 恢复。"""

    def __init__(self, data_dir):
        self.path = os.path.join(data_dir, STATE_FILE)

    # ---------- 写 ----------
    def save(self, canteens, mode="random", background="", canteen_filter=""):
        """
        把当前窗口树中"会变化的部分"以及全局设置写入磁盘。
        只保存必要字段，避免冗余，方便课程报告说明数据结构。
        """
        windows_state = {}
        for c in canteens:
            for f in c.floors:
                for w in f.windows:
                    windows_state[w.id] = {
                        "is_favorite": w.is_favorite,
                        "memo": w.memo,
                        "note_dishes": [d.to_dict() for d in w.note_dishes],
                    }
        payload = {
            "version": 1,
            "mode": mode,
            "background": background,
            "canteen_filter": canteen_filter,
            "windows": windows_state,
        }
        with open(self.path, "w", encoding="utf-8") as fp:
            json.dump(payload, fp, ensure_ascii=False, indent=2)
        return self.path

    # ---------- 读 ----------
    def load(self, canteens):
        """
        从磁盘恢复状态到已有的窗口树中。
        若文件不存在（首次启动）则保持 data_source 的初始占位状态。
        """
        if not os.path.exists(self.path):
            return {"mode": "random", "background": "", "canteen_filter": ""}
        try:
            with open(self.path, "r", encoding="utf-8") as fp:
                payload = json.load(fp)
        except (json.JSONDecodeError, OSError):
            return {"mode": "random", "background": "", "canteen_filter": ""}

        windows_state = payload.get("windows", {})
        for c in canteens:
            for f in c.floors:
                for w in f.windows:
                    st = windows_state.get(w.id)
                    if not st:
                        continue
                    w.is_favorite = bool(st.get("is_favorite", False))
                    w.memo = st.get("memo", "")
                    w.note_dishes = [Dish.from_dict(d)
                                     for d in st.get("note_dishes", [])]
        return {
            "mode": payload.get("mode", "random"),
            "background": payload.get("background", ""),
            "canteen_filter": payload.get("canteen_filter", ""),
        }
