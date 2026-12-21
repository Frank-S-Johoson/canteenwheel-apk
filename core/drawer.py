# -*- coding: utf-8 -*-
"""
drawer.py —— 抽取核心算法

两种模式（用户在需求中确认）：
  random   ：纯随机模式，全部窗口参与抽取（3 食堂 × 2 层 × 30 窗口 = 180 个）
  favorite ：收藏精选模式，仅收藏窗口参与抽取

抽取层级：先定食堂 -> 再定楼层 -> 再定窗口（即"三选一 / 二选一 / 三十选一"），
最终落到唯一一个窗口对象上。虽然结果是逐级选出的，但对每个窗口等概率，
因此等价于从窗口全集均匀随机；逐级实现是为了贴合交互演示与动画叙事。
"""

import random
from core.data_source import all_windows

MODE_RANDOM = "random"
MODE_FAVORITE = "favorite"
MODE_LABELS = {MODE_RANDOM: "纯随机模式", MODE_FAVORITE: "收藏精选模式"}


class Drawer:
    def __init__(self, canteens):
        self.canteens = canteens
        self.mode = MODE_RANDOM
        # 食堂范围限定："" 表示不限制；否则为某个食堂名（海棠/竹园/丁香）
        self.canteen_filter = ""

    def set_mode(self, mode):
        if mode in (MODE_RANDOM, MODE_FAVORITE):
            self.mode = mode

    def set_canteen_filter(self, name):
        """只允许三个食堂之一参与抽取；传空值恢复不限制。"""
        valid = {c.name for c in self.canteens}
        self.canteen_filter = name if name in valid else ""

    def candidate_pool(self):
        """按「食堂范围 -> 模式」两级过滤后返回候选窗口列表。"""
        pools = all_windows(self.canteens)
        if self.canteen_filter:
            pools = [w for w in pools if w.cafeteria == self.canteen_filter]
        if self.mode == MODE_FAVORITE:
            pools = [w for w in pools if w.is_favorite]
        return pools

    def draw(self):
        """
        执行一次抽取，返回抽中的 CafeWindow；无可用窗口时返回 None。
        收藏模式下若无任何收藏窗口，返回 None，由界面提示用户切换模式。
        """
        pool = self.candidate_pool()
        if not pool:
            return None
        return random.choice(pool)

    def draw_with_path(self):
        """
        返回 (window, path_dict)，path_dict 记录逐级选择结果，
        便于界面在塔罗牌上分别显示"食堂/楼层/窗口"。
        """
        w = self.draw()
        if w is None:
            return None, None
        return w, {"cafeteria": w.cafeteria, "floor": w.floor, "window": w.name}
