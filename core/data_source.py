# -*- coding: utf-8 -*-
"""
data_source.py —— 数据结构生成（★ 无任何预设菜品）

【重要 · 按最新需求】
  1) 窗口只使用数字编号：01 ~ 30，不再需要真实窗口名称，也不需要收集窗口名。
  2) 菜品全部由用户在实际使用时自行输入（在界面"新增菜品"），
     本文件不预设、不填充任何菜品；菜品与收藏状态由 storage.py 本地持久化。

因此本文件已经是"最终形态"，不需要再等待用户填入数据。
仅保留三个食堂 / 两层 / 每层 30 窗口这一骨架结构。
"""

from core.models import Cafeteria, Floor, CafeWindow

# 结构常量（需求已给定的骨架）
CANTEEN_NAMES = ["海棠餐厅", "竹园餐厅", "丁香餐厅"]  # 三选一
FLOOR_INDEXES = [1, 2]          # 二选一：1 层 / 2 层
WINDOWS_PER_FLOOR = 30          # 每层 30 个窗口，用数字编号 01~30


def build_canteens():
    """
    生成"3 食堂 × 2 楼层 × 30 窗口（纯数字编号）"骨架。
    窗口 id 规则：食堂拼音-楼层-两位编号，如 haitang-1-03。
    窗口显示名：仅数字编号 "01" ... "30"。
    菜品 note_dishes 初始为空，运行时由用户输入并持久化。
    """
    slug_map = {"海棠餐厅": "haitang", "竹园餐厅": "zhuyuan", "丁香餐厅": "dingxiang"}

    canteens = []
    for c_name in CANTEEN_NAMES:
        slug = slug_map.get(c_name, "canteen")
        floors = []
        for f_idx in FLOOR_INDEXES:
            windows = []
            for i in range(1, WINDOWS_PER_FLOOR + 1):
                windows.append(CafeWindow(
                    id=f"{slug}-{f_idx}-{i:02d}",
                    name=f"{i:02d}",          # 窗口只显示数字编号
                    cafeteria=c_name,
                    floor=f_idx,
                    note_dishes=[],           # 菜品：运行时用户输入，不预设
                    memo="",
                    is_favorite=False,
                ))
            floors.append(Floor(index=f_idx, windows=windows))
        canteens.append(Cafeteria(name=c_name, floors=floors))
    return canteens


def all_windows(canteens):
    """把所有窗口拍平成一个列表，便于随机抽取。"""
    return [w for c in canteens for f in c.floors for w in f.windows]
