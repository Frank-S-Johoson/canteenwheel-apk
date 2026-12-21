# -*- coding: utf-8 -*-
"""
tarot_card.py —— 塔罗牌抽取动画控件

v1.0.4 要点：
  - 牌背使用联网下载的公有领域无水印塔罗牌背（Grimaud 1898 红绿格纹），
    构建期随包打入 assets/card_back.jpg，运行时完全离线；
  - 正面与背面同色系：米白纸面 + 同源淡格纹底纹 + 西电红/蓝/墨绿文字，
    牌背贴图与正面底纹共用同一个纹理，色调一致；
  - 所有贴图按 "cover" 方式居中裁剪缩放（计算 tex_coords），不变形、不留白；
  - 卡片基类 Scatter，翻面用 width 收缩/展开，不存在 scale_x 动画；
  - 保留 Scatter 手势（可拖拽/旋转舞台），不绘制任何转轴或准星图形。
"""

import os

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.resources import resource_find
from kivy.uix.scatter import Scatter
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle, Rectangle, Line
from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.properties import StringProperty, NumericProperty

from core.theme import (
    XIDIAN_RED, XIDIAN_BLUE, TEXT_DARK,
    CARD_SUIT_SYMBOLS, CARD_RANK_POOL,
)

# 标准塔罗牌宽高比约 0.62（宽 / 高）
CARD_RATIO = 0.62

# 与牌背格纹图一致的纸面/墨色（米白 #F4EFE2、墨绿灰）
CARD_PAPER = (0.957, 0.937, 0.886, 1)
CARD_INK = (0.20, 0.26, 0.24, 1)

_CARD_TEXTURE = None


def _card_back_path():
    """定位随包牌背贴图；安卓上 __file__ 指向解压后的 app 目录。"""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidate = os.path.join(here, "assets", "card_back.jpg")
    if os.path.exists(candidate):
        return candidate
    return resource_find("assets/card_back.jpg") or resource_find("card_back.jpg")


def card_texture():
    """加载并缓存牌背贴图纹理（只翻转一次，避免上下颠倒）。"""
    global _CARD_TEXTURE
    if _CARD_TEXTURE is not None:
        return _CARD_TEXTURE
    path = _card_back_path()
    if not path:
        return None
    try:
        tex = CoreImage(path).texture
        try:
            tex.flip_vertical()   # 与 Kivy Image 显示方向一致
        except Exception:
            pass
        _CARD_TEXTURE = tex
    except Exception:
        _CARD_TEXTURE = None
    return _CARD_TEXTURE


def cover_texcoords(tex, w, h):
    """
    计算 "cover" 裁剪的 UV：等比放大贴图铺满 (w, h)，居中裁掉多余部分。

    兼容 POT 纹理（uvsize < 1，即有效图像只占纹理一部分）。
    Kivy Rectangle.tex_coords 顺序为 (TL, TR, BR, BL) 的 (u, v)。
    """
    if tex is None or w <= 0 or h <= 0:
        return None
    try:
        # Kivy 2.3 里 uvsize 是 tuple 属性，部分版本是方法，两者都兼容
        us = tex.uvsize
        if callable(us):
            us = us()
        uw, uv = us
        tw, th = tex.size
    except Exception:
        return None
    if tw <= 0 or th <= 0 or uw <= 0 or uv <= 0:
        return None

    img_ratio = (tw * uw) / float(th * uv)
    box_ratio = w / float(h)
    u0, u1, v0, v1 = 0.0, uw, 0.0, uv
    if img_ratio > box_ratio:
        # 贴图更宽 -> 左右各裁去一部分
        keep = box_ratio / img_ratio
        u0 = uw * (1.0 - keep) / 2.0
        u1 = uw - u0
    else:
        # 贴图更高 -> 上下各裁去一部分
        keep = img_ratio / box_ratio
        v0 = uv * (1.0 - keep) / 2.0
        v1 = uv - v0
    return (u0, v1, u1, v1, u1, v0, u0, v0)


class CardBack(Scatter):
    """牌背：真实塔罗牌背贴图 + 西电红描边，无转轴图形。"""

    def __init__(self, **kwargs):
        super().__init__(
            do_rotation=False, do_scale=False, do_translation=False,
            auto_bring_to_front=False, size_hint=(None, None), **kwargs
        )
        tex = card_texture()
        with self.canvas.before:
            Color(0, 0, 0, 0.22)
            self._shadow = RoundedRectangle(radius=[dp(10)])
            if tex is not None:
                Color(1, 1, 1, 1)
                self._face = Rectangle(texture=tex)
            else:
                # 贴图缺失时的兜底纸面（同色系米白）
                Color(*CARD_PAPER)
                self._face = RoundedRectangle(radius=[dp(10)])
            Color(*XIDIAN_RED[:3], 0.9)
            self._border = Line(width=dp(2))
            Color(1, 1, 1, 0.35)
            self._inner = Line(width=1)
        self.bind(size=self._layout, pos=self._layout)
        self._layout()

    def _layout(self, *args):
        w, h = self.size
        pad = dp(7)
        self._shadow.pos = (dp(4), -dp(6))
        self._shadow.size = (w, h)
        self._face.pos = (0, 0)
        self._face.size = (w, h)
        if isinstance(self._face, Rectangle) and not isinstance(
                self._face, RoundedRectangle):
            coords = cover_texcoords(self._face.texture, w, h)
            if coords:
                self._face.tex_coords = coords
        self._border.rectangle = (0, 0, w, h)
        self._inner.rectangle = (pad, pad, w - 2 * pad, h - 2 * pad)

    # 牌本身不消费触摸：交给 TarotStage 统一处理框内拖动与自动复位。
    # Scatter 默认会 grab touch，若不屏蔽，舞台的 on_touch_down 会被 super()
    # 提前返回 True，导致真实手指拖拽完全无反应。
    def on_touch_down(self, touch):
        return False

    def on_touch_move(self, touch):
        return False

    def on_touch_up(self, touch):
        return False


class TarotCard(Scatter):
    """牌面：米白纸面 + 同源淡格纹底纹，信息按纵向分区排布，互不重叠。"""

    cafeteria = StringProperty("")
    floor_text = StringProperty("")
    window_name = StringProperty("")
    rank = StringProperty("A")
    suit = StringProperty("♠")

    def __init__(self, cafeteria="", floor_text="", window_name="",
                 rank="A", suit=None, **kwargs):
        super().__init__(
            do_rotation=False, do_scale=False, do_translation=False,
            auto_bring_to_front=False, size_hint=(None, None), **kwargs
        )
        self.cafeteria = cafeteria
        self.floor_text = floor_text
        self.window_name = window_name
        self.rank = rank
        self.suit = suit or CARD_SUIT_SYMBOLS[0]
        self._build_face()

    def _build_face(self):
        tex = card_texture()
        with self.canvas.before:
            Color(0, 0, 0, 0.22)
            self._shadow = RoundedRectangle(radius=[dp(10)])
            # 米白纸面：与牌背格纹底同色
            Color(*CARD_PAPER)
            self._paper = RoundedRectangle(radius=[dp(10)])
            # 同源淡格纹底纹，使正反面色调/纹理一致
            if tex is not None:
                Color(1, 1, 1, 0.13)
                self._pattern = Rectangle(texture=tex)
            else:
                self._pattern = None
            Color(*XIDIAN_RED[:3], 0.9)
            self._border = Line(width=dp(2))
            Color(*CARD_INK[:3], 0.35)
            self._inner = Line(width=1)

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
        for w in (self.corner, self.cafe_label, self.floor_label,
                  self.window_label):
            self.add_widget(w)
        self.bind(size=self._layout, pos=self._layout)
        self._layout()

    def _layout(self, *args):
        w, h = self.size
        pad = dp(7)
        self._shadow.pos = (dp(4), -dp(6))
        self._shadow.size = (w, h)
        self._paper.pos = (0, 0)
        self._paper.size = (w, h)
        if self._pattern is not None:
            self._pattern.pos = (0, 0)
            self._pattern.size = (w, h)
            coords = cover_texcoords(self._pattern.texture, w, h)
            if coords:
                self._pattern.tex_coords = coords
        self._border.rectangle = (0, 0, w, h)
        self._inner.rectangle = (pad, pad, w - 2 * pad, h - 2 * pad)

        # 四个互不重叠的纵向分区（自上而下，底部不再放说明小字）
        bands = [
            (self.corner,       0.78, 0.16, dp(6)),
            (self.cafe_label,   0.64, 0.13, dp(4)),
            (self.floor_label,  0.51, 0.12, dp(4)),
            (self.window_label, 0.22, 0.28, dp(2)),
        ]
        for widget, y_frac, h_frac, side in bands:
            widget.pos = (side, h * y_frac)
            widget.size = (w - 2 * side, h * h_frac)
            widget.text_size = widget.size

    def on_touch_down(self, touch):
        return False

    def on_touch_move(self, touch):
        return False

    def on_touch_up(self, touch):
        return False


class TarotStage(FloatLayout):
    """
    三张牌的舞台：被外层"牌框"框定在左上角，可在框内拖动、松手自动复位。

    不再继承 Scatter：Scatter 的自由平移会连带影响父布局与动画定位。
    这里用两个 NumericProperty (drag_x/drag_y) 承载受限偏移，
    既方便 clamp 到框内，也方便用 Animation 平滑归零实现"自动复位"。
    """

    drag_x = NumericProperty(0)
    drag_y = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._backs = []
        self._front = None
        self._homes = []          # [(卡片, home_center_x, home_center_y, rotation, scale)]
        self._animating = False   # 抽取动画期间禁用拖拽，避免与动画抢属性
        self._touch_start = None
        self._active_touch = None
        self._generation = 0      # 每次抽取递增，用来作废上一轮残留回调
        self._pending = []        # 本轮已排期的 Clock 事件句柄
        self.bind(size=self._layout_children, pos=self._layout_children,
                  drag_x=self._on_drag, drag_y=self._on_drag)
        self.show_three_backs()

    # ---------- 框内拖动 / 自动复位 ----------
    def _capture_home(self):
        """记录每张牌的静止位姿，作为拖拽偏移与复位的基准。"""
        self._homes = [
            (card, card.center_x, card.center_y, card.rotation, card.scale)
            for card in self.children
        ]

    def _on_drag(self, *args):
        if self._animating:
            return
        for card, hx, hy, rot, sc in self._homes:
            if card not in self.children:
                continue
            card.center_x = hx + self.drag_x
            card.center_y = hy + self.drag_y
            # 轻微跟随倾斜，给出"拿在手里"的力量感
            card.rotation = rot + self.drag_x * 0.06

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        if self._animating or not self.collide_point(*touch.pos):
            return False
        touch.grab(self)
        self._active_touch = touch
        self._touch_start = (touch.x, touch.y)
        return True

    def on_touch_move(self, touch):
        # 不用 touch.grab_current is self：Kivy 把 grab 的控件存成 weakref.proxy，
        # 与真对象 is 比较恒为 False，真机上会导致拖拽完全无反应。
        if touch is not self._active_touch or self._animating:
            return super().on_touch_move(touch)
        sx, sy = self._touch_start
        # 限制在框内的小幅位移，牌不会越出左上角框定区域
        max_x, max_y = self.width * 0.08, self.height * 0.08
        self.drag_x = max(-max_x, min(max_x, touch.x - sx))
        self.drag_y = max(-max_y, min(max_y, touch.y - sy))
        return True

    def on_touch_up(self, touch):
        if touch is self._active_touch:
            touch.ungrab(self)
            self._active_touch = None
            self._touch_start = None
            # 松手自动复位：偏移平滑归零，牌回到静止位姿
            Animation(drag_x=0, drag_y=0, duration=0.5,
                      transition="out_back").start(self)
            return True
        return super().on_touch_up(touch)

    # ---------- 基础布局 ----------
    def _card_size(self):
        """固定宽高比，同时受舞台宽与高约束，避免细长条或溢出。"""
        w = min(self.width * 0.48, self.height * 0.38)
        w = max(w, dp(40))
        return (w, w / CARD_RATIO)

    def _pt(self, fx, fy):
        """
        局部比例 -> 绝对窗口坐标。

        Kivy 普通 Widget 的 pos 是绝对屏幕坐标（不是相对父容器），
        TarotStage 虽然是 FloatLayout，其子控件 CardBack/TarotCard 的
        center 也必须用绝对坐标，否则牌会被画到屏幕左下角、牌框里空无一物。
        """
        return (self.x + self.width * fx, self.y + self.height * fy)

    def _base_centers(self):
        return [
            self._pt(0.26, 0.58),
            self._pt(0.50, 0.62),
            self._pt(0.74, 0.58),
        ]

    def _layout_children(self, *args):
        cw, ch = self._card_size()
        for card, (cx, cy) in zip(self._backs, self._base_centers()):
            card.size = (cw, ch)
            card.center = (cx, cy)
        if not self._animating:
            self._capture_home()

    def _clear(self):
        # 先取消旧控件上的动画，避免已移除控件残留的 on_complete 回调再改 _backs
        for w in list(self.children):
            Animation.cancel_all(w)
            self.remove_widget(w)
        self._backs = []
        self._front = None

    # ---------- 重入保护 ----------
    def _schedule(self, fn, timeout):
        """排期一个只属于本轮抽取的回调；新一轮开始后旧回调自动作废。"""
        token = self._generation

        def guard(dt):
            if token != self._generation or not self._animating:
                return
            fn()

        ev = Clock.schedule_once(guard, timeout)
        self._pending.append(ev)
        return ev

    def _cancel_pending(self):
        for ev in self._pending:
            try:
                ev.cancel()
            except Exception:
                pass
        self._pending = []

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
        self._capture_home()

    # ---------- 抽取动画 ----------
    def play_draw(self, window, path, on_complete=None):
        """三背悬空 -> 拖拽聚拢 -> 一张翻面 -> 正面落定。返回是否已开始。"""
        if self._animating:
            return False            # 高频点击：直接拒绝重入，不重建牌阵
        self._generation += 1
        self._cancel_pending()
        self.show_three_backs()
        self._animating = True
        self.drag_x = 0
        self.drag_y = 0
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

        self._schedule(
            lambda: self._gather(window, path, on_complete), 0.48
        )
        return True

    def _gather(self, window, path, on_complete):
        cx, cy = self._pt(0.5, 0.60)
        for back in self._backs:
            Animation(
                center_x=cx, center_y=cy, rotation=0, scale=0.96,
                duration=0.30, transition="out_quad"
            ).start(back)
        self._schedule(
            lambda: self._flip(window, path, on_complete), 0.34
        )

    def _flip(self, window, path, on_complete):
        idx = 1  # 中间那张翻面
        if len(self._backs) <= idx:
            return
        back = self._backs[idx]
        cx, cy = back.center
        cw, ch = back.size

        # 其余两张退到两侧并淡出
        for i, other in enumerate(self._backs):
            if i == idx:
                continue
            Animation(
                center_x=self.x + self.width * (0.18 if i == 0 else 0.82),
                center_y=self.y + self.height * 0.46,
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
        if back not in self.children:
            return
        Animation.cancel_all(back)
        self.remove_widget(back)
        if back in self._backs:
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
            center_y=self.y + self.height * 0.62, scale=1.04,
            duration=0.22, transition="out_elastic"
        )
        anim.bind(on_complete=lambda *_: self._finish(on_complete))
        anim.start(front)

    def _finish(self, on_complete):
        """动画结束：解除拖拽锁，重新记录静止位姿供复位使用。"""
        self._animating = False
        self._cancel_pending()
        self._capture_home()
        if on_complete:
            on_complete()

    def reset_cards(self):
        """供外部/调试调用：立即复位到静止位姿。"""
        self.drag_x = 0
        self.drag_y = 0
        self._capture_home()
