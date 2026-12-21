# -*- coding: utf-8 -*-
"""
tarot_card.py —— 塔罗牌抽取动画控件

本次重做：
  - 三张牌背面同时悬空在上半屏，带拖拽/聚拢的力量感动画；
  - 其中一张沿 X 轴翻面，露出带纸面实体的正面；
  - 正面信息分区排布，不再重叠；
  - 不再绘制任何转轴/准星图形。
"""

from kivy.clock import Clock
from kivy.uix.scatter import Scatter
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.properties import StringProperty

from core.theme import (
    XIDIAN_RED, XIDIAN_BLUE, WHITE, TEXT_DARK,
    CARD_SUIT_SYMBOLS, CARD_RANK_POOL,
)


class CardBack(FloatLayout):
    """牌背：深蓝纸面 + 西电红几何纹样，无转轴图形。"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(0, 0, 0, 0.24)
            self._shadow = RoundedRectangle(radius=[dp(16)])
            Color(*XIDIAN_BLUE)
            self._paper = RoundedRectangle(radius=[dp(14)])
            Color(*XIDIAN_RED[:3], 0.75)
            self._border = Line(width=dp(2.5), radius=[dp(14)])
            Color(1, 1, 1, 0.22)
            self._inner = Line(width=dp(1), radius=[dp(10)])
            Color(1, 1, 1, 0.12)
            self._emblem = Ellipse()
        self.hint = Label(
            text="？", font_size=sp(46), bold=True,
            color=(1, 1, 1, 0.78), size_hint=(None, None),
        )
        self.add_widget(self.hint)
        self.bind(pos=self._layout, size=self._layout)
        self._layout()

    def _layout(self, *args):
        x, y = self.pos
        w, h = self.size
        pad = dp(7)
        self._shadow.pos = (x + dp(4), y - dp(6))
        self._shadow.size = (w, h)
        self._paper.pos = (x, y)
        self._paper.size = (w, h)
        self._border.rectangle = (x, y, w, h)
        self._inner.rectangle = (x + pad, y + pad, w - 2 * pad, h - 2 * pad)
        e = min(w, h) * 0.34
        self._emblem.pos = (x + (w - e) / 2, y + (h - e) / 2)
        self._emblem.size = (e, e)
        self.hint.size = (w, h)
        self.hint.pos = (x, y)


class TarotCard(FloatLayout):
    """牌面：带纸面实体的正面，信息分区排布，互不重叠。"""

    cafeteria = StringProperty("")
    floor_text = StringProperty("")
    window_name = StringProperty("")
    rank = StringProperty("A")
    suit = StringProperty("♠")

    def __init__(self, cafeteria="", floor_text="", window_name="",
                 rank="A", suit=None, **kwargs):
        super().__init__(**kwargs)
        self.cafeteria = cafeteria
        self.floor_text = floor_text
        self.window_name = window_name
        self.rank = rank
        self.suit = suit or CARD_SUIT_SYMBOLS[0]
        self._build_face()

    def _build_face(self):
        with self.canvas.before:
            Color(0, 0, 0, 0.24)
            self._shadow = RoundedRectangle(radius=[dp(16)])
            Color(1, 1, 1, 1)
            self._paper = RoundedRectangle(radius=[dp(14)])
            Color(*XIDIAN_RED[:3], 0.9)
            self._border = Line(width=dp(2.5), radius=[dp(14)])
            Color(*XIDIAN_BLUE[:3], 0.35)
            self._inner = Line(width=dp(1), radius=[dp(10)])

        self.corner = Label(
            text=f"{self.rank}\n{self.suit}", halign="left", valign="top",
            font_size=sp(15), bold=True, color=XIDIAN_RED,
            size_hint=(None, None),
        )
        self.cafe_label = Label(
            text=self.cafeteria, halign="center", valign="middle",
            font_size=sp(17), bold=True, color=TEXT_DARK,
            size_hint=(None, None),
        )
        self.floor_label = Label(
            text=self.floor_text, halign="center", valign="middle",
            font_size=sp(15), color=XIDIAN_BLUE,
            size_hint=(None, None),
        )
        self.window_label = Label(
            text=self.window_name, halign="center", valign="middle",
            font_size=sp(40), bold=True, color=XIDIAN_RED,
            size_hint=(None, None),
        )
        self.foot_label = Label(
            text="食堂 · 楼层 · 窗口", halign="center", valign="middle",
            font_size=sp(11), color=(0.45, 0.48, 0.52, 1),
            size_hint=(None, None),
        )
        for w in (self.corner, self.cafe_label, self.floor_label,
                  self.window_label, self.foot_label):
            self.add_widget(w)
        self.bind(pos=self._layout, size=self._layout)
        self._layout()

    def _layout(self, *args):
        x, y = self.pos
        w, h = self.size
        pad = dp(8)
        self._shadow.pos = (x + dp(4), y - dp(6))
        self._shadow.size = (w, h)
        self._paper.pos = (x, y)
        self._paper.size = (w, h)
        self._border.rectangle = (x, y, w, h)
        self._inner.rectangle = (x + pad, y + pad, w - 2 * pad, h - 2 * pad)

        self.corner.pos = (x + dp(12), y + h - dp(62))
        self.corner.size = (dp(64), dp(54))
        self.corner.text_size = self.corner.size

        self.cafe_label.pos = (x, y + h * 0.66)
        self.cafe_label.size = (w, h * 0.14)
        self.cafe_label.text_size = self.cafe_label.size

        self.floor_label.pos = (x, y + h * 0.52)
        self.floor_label.size = (w, h * 0.12)
        self.floor_label.text_size = self.floor_label.size

        self.window_label.pos = (x, y + h * 0.26)
        self.window_label.size = (w, h * 0.24)
        self.window_label.text_size = self.window_label.size

        self.foot_label.pos = (x, y + h * 0.10)
        self.foot_label.size = (w, h * 0.10)
        self.foot_label.text_size = self.foot_label.size


class TarotStage(Scatter):
    """三张牌的舞台：可拖拽，动画时三背悬空、聚拢、翻面。"""

    def __init__(self, **kwargs):
        super().__init__(
            do_rotation=True, do_scale=True, do_translation=True,
            auto_bring_to_front=True, **kwargs
        )
        self._backs = []
        self._front = None
        self.bind(size=self._layout_children)
        self.show_three_backs()

    # ---------- 基础布局 ----------
    def _card_size(self):
        return (self.width * 0.30, self.height * 0.82)

    def _base_centers(self):
        return [
            (self.width * 0.22, self.height * 0.56),
            (self.width * 0.50, self.height * 0.60),
            (self.width * 0.78, self.height * 0.56),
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
        """静止状态也展示三张背面牌。"""
        self._clear()
        cw, ch = self._card_size()
        for i, (cx, cy) in enumerate(self._base_centers()):
            back = CardBack()
            back.size = (cw, ch)
            back.center = (cx, cy)
            back.rotation = (-14, 0, 14)[i]
            back.scale = 0.92
            self.add_widget(back)
            self._backs.append(back)

    # ---------- 抽取动画 ----------
    def play_draw(self, window, path, on_complete=None):
        """三背悬空 -> 拖拽聚拢 -> 一张翻面 -> 正面落定。"""
        self.show_three_backs()
        Animation(scale=1, rotation=0, x=0, y=0, duration=0.18).start(self)
        centers = self._base_centers()

        # 第一段：三张牌从下方被“甩”上来，带 out_back 力量感
        for i, (back, (cx, cy)) in enumerate(zip(self._backs, centers)):
            back.center = (cx, cy - self.height * 0.20)
            back.scale = 0.78
            back.rotation = (-26, 0, 26)[i]
            anim = Animation(
                center_y=cy, scale=1.02, rotation=(-14, 0, 14)[i],
                duration=0.42, transition="out_back"
            )
            anim.start(back)

        # 第二段：向中心聚拢，像被手攥住
        Clock.schedule_once(
            lambda dt: self._gather(window, path, on_complete), 0.48
        )

    def _gather(self, window, path, on_complete):
        cx, cy = self.width * 0.5, self.height * 0.58
        for back in self._backs:
            anim = Animation(
                center_x=cx, center_y=cy, rotation=0, scale=0.96,
                duration=0.30, transition="out_quad"
            )
            anim.start(back)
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
                center_x=self.width * (0.16 if i == 0 else 0.84),
                center_y=self.height * 0.44,
                scale=0.72, opacity=0.25,
                duration=0.38, transition="out_quad"
            ).start(other)

        # 沿 X 轴翻面（2D 模拟）：压扁 -> 换正面 -> 展开
        shrink = Animation(scale_x=0.02, duration=0.16,
                           transition="in_quad")
        shrink.bind(on_complete=lambda *_: self._show_front(
            back, window, path, (cx, cy), (cw, ch), on_complete
        ))
        shrink.start(back)

    def _show_front(self, back, window, path, center, size, on_complete):
        self.remove_widget(back)
        self._backs.remove(back)
        rank = CARD_RANK_POOL[(sum(map(ord, window.id)) % len(CARD_RANK_POOL))]
        suit = CARD_SUIT_SYMBOLS[(sum(map(ord, window.name)) % len(CARD_SUIT_SYMBOLS))]
        front = TarotCard(
            cafeteria=path["cafeteria"],
            floor_text=f"{path['floor']} 层",
            window_name=path["window"],
            rank=rank, suit=suit,
        )
        front.size = size
        front.center = center
        front.scale_x = 0.02
        front.scale = 1.0
        self.add_widget(front)
        self._front = front
        expand = Animation(scale_x=1, duration=0.30, transition="out_back")
        expand.bind(on_complete=lambda *_: self._settle(front, on_complete))
        expand.start(front)

    def _settle(self, front, on_complete):
        # 落定时轻微上浮，强化“悬空”感
        anim = Animation(
            center_y=self.height * 0.62, scale=1.04,
            duration=0.22, transition="out_elastic"
        )
        if on_complete:
            anim.bind(on_complete=lambda *_: on_complete())
        anim.start(front)

    def reset_transform(self):
        Animation(scale=1, rotation=0, x=0, y=0, duration=0.3).start(self)
