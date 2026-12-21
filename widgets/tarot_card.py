# -*- coding: utf-8 -*-
"""
tarot_card.py —— 塔罗牌抽取动画控件（本作业的核心视觉特效）

需求拆解：
  1) "塔罗牌旋转拖拽效果" —— 牌可随手指旋转、拖拽，松手带惯性回弹；
  2) "团成一团再展开"     —— 抽取时牌先缩放+旋转收缩成一团，再旋转展开。

技术实现：
  - 用 Scatter 承载牌面，天然支持触摸旋转/拖拽/缩放（触屏友好）；
  - 用 kivy.animation.Animation 串接"收缩 -> 展开"两段动画；
  - 牌面用 canvas 绘制圆角矩形边框 + Label 显示食堂/楼层/窗口；
  - 数字采用扑克牌艺术字体（卡面角标 rank + 花色符号），
    汉字采用风格化中文字体（assets/fonts 中可替换）。
"""

from kivy.uix.scatter import Scatter
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.properties import StringProperty, ListProperty

from core.theme import (
    XIDIAN_RED, XIDIAN_BLUE, WHITE, TEXT_DARK,
    CARD_SUIT_SYMBOLS, CARD_RANK_POOL,
)


class TarotCard(FloatLayout):
    """单张塔罗牌：显示一个抽取结果。"""

    cafeteria = StringProperty("")
    floor_text = StringProperty("")
    window_name = StringProperty("")
    rank = StringProperty("A")          # 扑克牌点数（艺术字体显示）
    suit = StringProperty("♠")          # 花色
    card_font = StringProperty("")      # 数字艺术字体名（空则用默认）
    cn_font = StringProperty("")        # 中文风格字体名（空则用默认）

    def __init__(self, cafeteria="", floor_text="", window_name="",
                 rank="A", suit=None, **kwargs):
        super().__init__(**kwargs)
        self.cafeteria = cafeteria
        self.floor_text = floor_text
        self.window_name = window_name
        self.rank = rank
        self.suit = suit or CARD_SUIT_SYMBOLS[0]
        self._build_card_face()

    def _build_card_face(self):
        """用 canvas 绘制牌面边框与装饰线。"""
        with self.canvas.before:
            Color(*WHITE)
            self._paper = RoundedRectangle(radius=[dp(14)])
            Color(*XIDIAN_BLUE[:3] + (1.0,))
            self._frame = Line(width=dp(2), radius=[dp(14)])
            Color(*XIDIAN_RED[:3] + (0.6,))
            self._inner = Line(width=dp(1), radius=[dp(10)])
        self.bind(pos=self._layout, size=self._layout)

        # 角标：扑克牌点数 + 花色（艺术字体）
        self.corner = Label(
            text=f"{self.rank}\n{self.suit}", halign="left", valign="top",
            font_size=sp(22), font_name=self.card_font or "Roboto",
            color=XIDIAN_RED, size_hint=(None, None), size=(dp(70), dp(70)),
        )
        self.add_widget(self.corner)

        # 主信息：食堂 / 楼层 / 窗口（中文字体风格）
        self.info = Label(
            text=f"{self.cafeteria}\n{self.floor_text}\n{self.window_name}",
            halign="center", valign="middle", font_size=sp(20),
            font_name=self.cn_font or "Roboto",
            color=TEXT_DARK, line_height=1.5,
        )
        self.add_widget(self.info)
        self._layout()

    def _layout(self, *args):
        x, y = self.pos
        w, h = self.size
        pad = dp(8)
        self._paper.pos = (x, y)
        self._paper.size = (w, h)
        self._frame.rectangle = (x, y, w, h)
        self._inner.rectangle = (x + pad, y + pad, w - 2 * pad, h - 2 * pad)
        self.corner.pos = (x + dp(12), y + h - dp(58))
        self.info.pos = (x, y)
        self.info.size = (w, h)


class TarotStage(Scatter):
    """
    可旋转拖拽的塔罗牌舞台。
    Scatter 自带触摸变换：单指拖拽平移、双指旋转/缩放，天然适配安卓触屏。
    do_rotation/do_scale 打开，auto_bring_to_front 让操作的牌置顶。
    """

    def __init__(self, **kwargs):
        super().__init__(
            do_rotation=True, do_scale=True, do_translation=True,
            auto_bring_to_front=True, **kwargs
        )
        self.card = None

    def show_card(self, window, path):
        """替换牌面为新的抽取结果。"""
        if self.card is not None:
            self.remove_widget(self.card)
        rank = CARD_RANK_POOL[(sum(map(ord, window.id)) % len(CARD_RANK_POOL))]
        suit = CARD_SUIT_SYMBOLS[(sum(map(ord, window.name)) % len(CARD_SUIT_SYMBOLS))]
        self.card = TarotCard(
            cafeteria=path["cafeteria"],
            floor_text=f"{path['floor']} 层",
            window_name=path["window"],
            rank=rank, suit=suit,
            size_hint=(0.72, 0.86), pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.add_widget(self.card)

    def play_bunch_unfold(self, on_complete=None):
        """
        "团成一团再展开"动画：
          第一段：scale -> 0.05，rotation += 540，快速收缩成团（out_quad）；
          第二段：scale -> 1，rotation 回正，弹性展开（out_back）。
        on_complete 在展开结束后回调，界面据此显示最终结果。
        """
        self.scale = 1
        bunch = Animation(scale=0.05, rotation=self.rotation + 540,
                          duration=0.45, transition="out_quad")
        unfold = Animation(scale=1, rotation=0,
                           duration=0.7, transition="out_back")
        chain = bunch + unfold
        if on_complete:
            chain.bind(on_complete=lambda *_: on_complete())
        chain.start(self)

    def reset_transform(self):
        """把舞台的旋转/缩放/位移还原。"""
        Animation(scale=1, rotation=0, x=0, y=0, duration=0.3).start(self)
