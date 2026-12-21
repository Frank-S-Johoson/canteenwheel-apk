# -*- coding: utf-8 -*-
"""
tarot_card.py —— 塔罗牌抽取动画控件

修正要点（v1.0.3）：
  - 卡牌按固定宽高比 0.62 计算尺寸，不再是"按舞台宽取宽、按舞台高取高"的细长条；
  - 卡片基类改用 Scatter，scale / rotation 才是真实变换属性；
    原先用 FloatLayout 动画 scale_x（不存在的属性）会在 Animation.start 抛异常导致闪退；
  - 翻面用 width 收缩/展开（2D 模拟沿 X 轴翻转），不依赖不存在的 scale_x；
  - 纸面与文字统一用控件自身局部坐标绘制，避免位置错乱重叠；
  - 保留 Scatter 手势（可拖拽/旋转舞台），不绘制任何转轴或准星图形。
"""

from kivy.clock import Clock
from kivy.uix.scatter import Scatter
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.properties import StringProperty

from core.theme import (
    XIDIAN_RED, XIDIAN_BLUE, TEXT_DARK,
    CARD_SUIT_SYMBOLS, CARD_RANK_POOL,
)

# 标准塔罗牌宽高比约 0.62（宽 / 高）
CARD_RATIO = 0.62


class CardBack(Scatter):
    """牌背：深蓝纸面 + 西电红描边，无转轴图形。"""

    def __init__(self, **kwargs):
        super().__init__(
            do_rotation=False, do_scale=False, do_translation=False,
            auto_bring_to_front=False, **kwargs
        )
        with self.canvas.before:
            Color(0, 0, 0, 0.22)
            self._shadow = RoundedRectangle(radius=[dp(10)])
            Color(*XIDIAN_BLUE)
            self._paper = RoundedRectangle(radius=[dp(10)])
            Color(*XIDIAN_RED[:3], 0.9)
            self._border = Line(width=dp(2), radius=[dp(10)])
            Color(1, 1, 1, 0.20)
            self._inner = Line(width=1, radius=[dp(7)])
        self.hint = Label(
            text="？", font_size=sp(30), bold=True,
            color=(1, 1, 1, 0.85), size_hint=(None, None),
            halign="center", valign="middle",
        )
        self.add_widget(self.hint)
        self.bind(size=self._layout)
        self._layout()

    def _layout(self, *args):
        w, h = self.size
        pad = dp(7)
        self._shadow.pos = (dp(4), -dp(6))
        self._shadow.size = (w, h)
        self._paper.pos = (0, 0)
        self._paper.size = (w, h)
        self._border.rectangle = (0, 0, w, h)
        self._inner.rectangle = (pad, pad, w - 2 * pad, h - 2 * pad)
        self.hint.pos = (0, 0)
        self.hint.size = (w, h)
        self.hint.text_size = (w, h)


class TarotCard(Scatter):
    """牌面：带纸面实体的正面，信息按纵向分区排布，互不重叠。"""

    cafeteria = StringProperty("")
    floor_text = StringProperty("")
    window_name = StringProperty("")
    rank = StringProperty("A")
    suit = StringProperty("♠")

    def __init__(self, cafeteria="", floor_text="", window_name="",
                 rank="A", suit=None, **kwargs):
        super().__init__(
            do_rotation=False, do_scale=False, do_translation=False,
            auto_bring_to_front=False, **kwargs
        )
        self.cafeteria = cafeteria
        self.floor_text = floor_text
        self.window_name = window_name
        self.rank = rank
        self.suit = suit or CARD_SUIT_SYMBOLS[0]
        self._build_face()

    def _build_face(self):
        with self.canvas.before:
            Color(0, 0, 0, 0.22)
            self._shadow = RoundedRectangle(radius=[dp(10)])
            Color(1, 1, 1, 1)
            self._paper = RoundedRectangle(radius=[dp(10)])
            Color(*XIDIAN_RED[:3], 0.9)
            self._border = Line(width=dp(2), radius=[dp(10)])
            Color(*XIDIAN_BLUE[:3], 0.30)
            self._inner = Line(width=1, radius=[dp(7)])

        self.corner = Label(
            text=f"{self.rank}\n{self.suit}", halign="left", valign="top",
            font_size=sp(13), bold=True, color=XIDIAN_RED,
            size_hint=(None, None),
        )
        self.cafe_label = Label(
            text=self.cafeteria, halign="center", valign="middle",
            font_size=sp(14), bold=True, color=TEXT_DARK,
            size_hint=(None, None),
        )
        self.floor_label = Label(
            text=self.floor_text, halign="center", valign="middle",
            font_size=sp(12), color=XIDIAN_BLUE,
            size_hint=(None, None),
        )
        self.window_label = Label(
            text=self.window_name, halign="center", valign="middle",
            font_size=sp(30), bold=True, color=XIDIAN_RED,
            size_hint=(None, None),
        )
        self.foot_label = Label(
            text="食堂 · 楼层 · 窗口", halign="center", valign="middle",
            font_size=sp(9), color=(0.45, 0.48, 0.52, 1),
            size_hint=(None, None),
        )
        for w in (self.corner, self.cafe_label, self.floor_label,
                  self.window_label, self.foot_label):
            self.add_widget(w)
        self.bind(size=self._layout)
        self._layout()

    def _layout(self, *args):
        w, h = self.size
        pad = dp(7)
        self._shadow.pos = (dp(4), -dp(6))
        self._shadow.size = (w, h)
        self._paper.pos = (0, 0)
        self._paper.size = (w, h)
        self._border.rectangle = (0, 0, w, h)
        self._inner.rectangle = (pad, pad, w - 2 * pad, h - 2 * pad)

        # 五个互不重叠的纵向分区（自上而下）
        bands = [
            (self.corner,       0.78, 0.16, dp(6)),
            (self.cafe_label,   0.64, 0.13, dp(4)),
            (self.floor_label,  0.51, 0.12, dp(4)),
            (self.window_label, 0.26, 0.24, dp(2)),
            (self.foot_label,   0.09, 0.11, dp(2)),
        ]
        for widget, y_frac, h_frac, side in bands:
            widget.pos = (side, h * y_frac)
            widget.size = (w - 2 * side, h * h_frac)
            widget.text_size = widget.size


class TarotStage(Scatter):
    """三张牌的舞台：可拖拽，动画时三背悬空、聚拢、翻面。"""

    def __init__(self, **kwargs):
        super().__init__(
            do_rotation=True, do_scale=True, do_translation=True,
            auto_bring_to_front=False, **kwargs
        )
        self._backs = []
        self._front = None
        self.bind(size=self._layout_children)
        self.show_three_backs()

    # ---------- 基础布局 ----------
    def _card_size(self):
        """固定宽高比，同时受舞台宽与高约束，避免细长条或溢出。"""
        w = min(self.width * 0.46, self.height * 0.36)
        w = max(w, dp(40))
        return (w, w / CARD_RATIO)

    def _base_centers(self):
        return [
            (self.width * 0.26, self.height * 0.58),
            (self.width * 0.50, self.height * 0.62),
            (self.width * 0.74, self.height * 0.58),
        ]

    def _layout_children(self, *args):
        cw, ch = self._card_size()
        for card, (cx, cy) in zip(self._backs, self._base_centers()):
            card.size = (cw, ch)
            card.center = (cx, cy)

    def _clear(self):
        for w in list(self.children):
            self.remove_widget(w)
        self._backs = []
        self._front = None

    def show_three_backs(self):
        """静止状态也展示三张背面牌（扇形错落）。"""
        self._clear()
        cw, ch = self._card_size()
        for i, (cx, cy) in enumerate(self._base_centers()):
            back = CardBack()
            back.size = (cw, ch)
            back.center = (cx, cy)
            back.rotation = (-12, 0, 12)[i]
            back.scale = 0.94
            self.add_widget(back)
            self._backs.append(back)

    # ---------- 抽取动画 ----------
    def play_draw(self, window, path, on_complete=None):
        """三背悬空 -> 拖拽聚拢 -> 一张翻面 -> 正面落定。"""
        self.show_three_backs()
        Animation(scale=1, rotation=0, duration=0.18).start(self)
        centers = self._base_centers()

        # 第一段：三张牌从下方被"甩"上来，带 out_back 力量感
        for i, (back, (cx, cy)) in enumerate(zip(self._backs, centers)):
            back.center = (cx, cy - self.height * 0.20)
            back.scale = 0.78
            back.rotation = (-24, 0, 24)[i]
            Animation(
                center_y=cy, scale=1.0, rotation=(-12, 0, 12)[i],
                duration=0.42, transition="out_back"
            ).start(back)

        Clock.schedule_once(
            lambda dt: self._gather(window, path, on_complete), 0.48
        )

    def _gather(self, window, path, on_complete):
        cx, cy = self.width * 0.5, self.height * 0.60
        for back in self._backs:
            Animation(
                center_x=cx, center_y=cy, rotation=0, scale=0.96,
                duration=0.30, transition="out_quad"
            ).start(back)
        Clock.schedule_once(
            lambda dt: self._flip(window, path, on_complete), 0.34
        )

    def _flip(self, window, path, on_complete):
        idx = 1  # 中间那张翻面
        back = self._backs[idx]
        cx, cy = back.center
        cw, ch = back.size

        # 其余两张退到两侧并淡出
        for i, other in enumerate(self._backs):
            if i == idx:
                continue
            Animation(
                center_x=self.width * (0.18 if i == 0 else 0.82),
                center_y=self.height * 0.46,
                scale=0.74, opacity=0.28,
                duration=0.38, transition="out_quad"
            ).start(other)

        # 沿 X 轴翻面（2D 模拟）：宽度压到接近 0 -> 换正面 -> 展开
        thin = dp(4)
        shrink = Animation(width=thin, x=cx - thin / 2.0,
                           duration=0.18, transition="in_quad")
        shrink.bind(on_complete=lambda *_: self._show_front(
            back, window, path, (cx, cy), (cw, ch), on_complete
        ))
        shrink.start(back)

    def _show_front(self, back, window, path, center, size, on_complete):
        self.remove_widget(back)
        self._backs.remove(back)
        rank = CARD_RANK_POOL[sum(map(ord, str(window.id))) % len(CARD_RANK_POOL)]
        suit = CARD_SUIT_SYMBOLS[sum(map(ord, str(window.name))) % len(CARD_SUIT_SYMBOLS)]
        front = TarotCard(
            cafeteria=path["cafeteria"],
            floor_text=f"{path['floor']} 层",
            window_name=path["window"],
            rank=rank, suit=suit,
        )
        cx, cy = center
        cw, ch = size
        thin = dp(4)
        front.size = (thin, ch)
        front.pos = (cx - thin / 2.0, cy - ch / 2.0)
        self.add_widget(front)
        self._front = front
        expand = Animation(width=cw, x=cx - cw / 2.0,
                           duration=0.30, transition="out_back")
        expand.bind(on_complete=lambda *_: self._settle(front, on_complete))
        expand.start(front)

    def _settle(self, front, on_complete):
        # 落定时轻微上浮，强化"悬空"感
        anim = Animation(
            center_y=self.height * 0.62, scale=1.04,
            duration=0.22, transition="out_elastic"
        )
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(front)

    def reset_transform(self):
        Animation(scale=1, rotation=0, duration=0.3).start(self)
