# -*- coding: utf-8 -*-
"""favorite_editor.py —— 已收藏窗口的独立编辑列表。"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.metrics import dp, sp
from kivy.graphics import Color, RoundedRectangle

from core.data_source import all_windows


class FavoriteRow(BoxLayout):
    """一行：窗口标识 + 备注输入 + 已有菜品。"""

    def __init__(self, window_obj, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None,
                         height=dp(118), spacing=dp(4),
                         padding=[dp(6), dp(6)], **kwargs)
        self.window_obj = window_obj
        with self.canvas.before:
            Color(1, 1, 1, 0.82)
            self._bg = RoundedRectangle(radius=[dp(10)])
        self.bind(pos=self._update, size=self._update)

        self.add_widget(Label(
            text=window_obj.label(), size_hint_y=None, height=dp(24),
            font_size=sp(14), bold=True, color=(0, 0.25, 0.51, 1),
        ))
        dishes = "、".join(d.name for d in window_obj.note_dishes) or "（暂无备注菜品）"
        self.add_widget(Label(
            text="菜品：" + dishes, size_hint_y=None, height=dp(22),
            font_size=sp(12), color=(0.3, 0.3, 0.3, 1),
        ))
        self.memo = TextInput(
            text=window_obj.memo or "", hint_text="编辑这个窗口的备注…",
            size_hint_y=None, height=dp(54), font_size=sp(13),
            multiline=True, background_color=(1, 1, 1, 0.9),
        )
        self.memo.bind(text=self._on_memo)
        self.add_widget(self.memo)

    def _update(self, *args):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _on_memo(self, instance, value):
        self.window_obj.memo = value


class FavoriteEditor(BoxLayout):
    """收藏窗口编辑面板，可放进 Popup。"""

    def __init__(self, screen, on_close=None, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(8),
                         padding=[dp(10), dp(10)], **kwargs)
        self.screen = screen
        self.on_close = on_close

        self.add_widget(Label(
            text="已收藏窗口 · 备注编辑", size_hint_y=None, height=dp(34),
            font_size=sp(18), bold=True, color=(175/255, 33/255, 37/255, 1),
        ))
        scroll = ScrollView(size_hint=(1, 1))
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                        spacing=dp(8))
        box.bind(minimum_height=box.setter("height"))

        favorites = [w for w in all_windows(screen.canteens) if w.is_favorite]
        if not favorites:
            box.add_widget(Label(
                text="还没有收藏窗口。\n抽取后点「收藏/取消当前窗口」即可加入。",
                size_hint_y=None, height=dp(90), font_size=sp(14),
            ))
        else:
            for w in favorites:
                box.add_widget(FavoriteRow(w))

        scroll.add_widget(box)
        self.add_widget(scroll)

        btn_bar = BoxLayout(orientation="horizontal", size_hint_y=None,
                            height=dp(46), spacing=dp(8))
        close_btn = Button(text="完成", font_size=sp(14),
                           background_color=(0, 65/255, 130/255, 1))
        close_btn.bind(on_press=self._close)
        btn_bar.add_widget(close_btn)
        self.add_widget(btn_bar)

    def _close(self, *args):
        self.screen.save_state()
        if self.on_close:
            self.on_close()
