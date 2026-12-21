# -*- coding: utf-8 -*-
"""
models.py —— 业务数据模型（纯数据类，不含任何界面代码）

层级关系：
    食堂 Cafeteria (海棠 / 竹园 / 丁香)
        └── 楼层 Floor (1 层 / 2 层)
                └── 窗口 CafeWindow (每层 30 个)
                        └── 备注菜品 Dish (由用户后续填入)

抽取逻辑（按需求确认）：
    默认随机模式 —— 从全部窗口中等概率抽取；
    收藏精选模式 —— 仅从被收藏的窗口中抽取。
    抽中后落到具体窗口，展示该窗口备注过的菜品列表。
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Dish:
    """菜品：可由用户自定义新增，支持收藏标记。"""
    id: str                 # 唯一标识（本地生成）
    name: str               # 菜品名称
    tags: str = ""          # 标签，如"清淡""盖章""辣"
    is_favorite: bool = False   # 是否收藏

    def to_dict(self):
        return {"id": self.id, "name": self.name,
                "tags": self.tags, "is_favorite": self.is_favorite}

    @staticmethod
    def from_dict(d):
        return Dish(d.get("id", ""), d.get("name", ""),
                    d.get("tags", ""), d.get("is_favorite", False))


@dataclass
class CafeWindow:
    """窗口：抽取的最小落点，承载备注菜品与便签。"""
    id: str                          # 唯一标识，如 "haitang-1-03"
    name: str                        # 窗口名称（用户后续填入）
    cafeteria: str                   # 所属食堂
    floor: int                       # 所属楼层
    note_dishes: List[Dish] = field(default_factory=list)  # 该窗口备注过的菜品
    memo: str = ""                   # 便签备忘内容
    is_favorite: bool = False        # 窗口收藏标记（收藏精选模式据此筛选）

    def label(self):
        """返回完整落点文案：食堂 + 楼层 + 窗口。"""
        return f"{self.cafeteria} · {self.floor}层 · {self.name}"

    def to_dict(self):
        return {
            "id": self.id, "name": self.name,
            "cafeteria": self.cafeteria, "floor": self.floor,
            "note_dishes": [d.to_dict() for d in self.note_dishes],
            "memo": self.memo, "is_favorite": self.is_favorite,
        }

    @staticmethod
    def from_dict(d):
        return CafeWindow(
            d.get("id", ""), d.get("name", ""),
            d.get("cafeteria", ""), d.get("floor", 1),
            [Dish.from_dict(x) for x in d.get("note_dishes", [])],
            d.get("memo", ""), d.get("is_favorite", False),
        )


@dataclass
class Floor:
    """楼层：归属某食堂，包含若干窗口。"""
    index: int                               # 楼层号，如 1、2
    windows: List[CafeWindow] = field(default_factory=list)

    def to_dict(self):
        return {"index": self.index,
                "windows": [w.to_dict() for w in self.windows]}

    @staticmethod
    def from_dict(d):
        return Floor(d.get("index", 1),
                     [CafeWindow.from_dict(w) for w in d.get("windows", [])])


@dataclass
class Cafeteria:
    """食堂：顶层选择项，包含两层。"""
    name: str
    floors: List[Floor] = field(default_factory=list)

    def to_dict(self):
        return {"name": self.name,
                "floors": [f.to_dict() for f in self.floors]}

    @staticmethod
    def from_dict(d):
        return Cafeteria(d.get("name", ""),
                         [Floor.from_dict(f) for f in d.get("floors", [])])
