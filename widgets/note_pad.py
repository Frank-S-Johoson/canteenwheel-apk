# -*- coding: utf-8 -*-
"""
note_pad.py —— 便签备忘控件

便签样式：淡黄色纸片 + 阴影 + 手写风格字体占位，贴合"便签备忘"意象。
内容绑定到当前抽中窗口的 memo 字段，改动后由主程序统一保存。
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.properties import ObjectProperty

NOTE_BG = (1.0, 0.96, 0.78, 0.95)   # 便签淡黄
NOTE_EDGE = (0.85, 0.78, 0.42, 1.0)


class NotePad(BoxLayout):
    """便签：标题 + 多行文本输入区。"""
    target_window = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(4), **kwargs)
        with self.canvas.before:
            Color(*NOTE_BG)
            self._bg = RoundedRectangle(radius=[dp(8)])
            Color(*NOTE_EDGE)
            self._edge = Line(width=1, radius=[dp(8)])
        self.bind(pos=self._update, size=self._update)

        self.title = Label(
            text="📝 便签备忘", size_hint=(1, 0.18),
            font_size=sp(15), bold=True, color=(0.4, 0.3, 0.05, 1),
        )
        self.text = TextInput(
            text="", hint_text="记录这个窗口的备注…",
            size_hint=(1, 0.82), background_color=(0, 0, 0, 0),
            foreground_color=(0.2, 0.18, 0.1, 1),
            font_size=sp(14), multiline=True,
        )
        self.add_widget(self.title)
        self.add_widget(self.text)
        self.text.bind(text=self._on_text)

    def _update(self, *args):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._edge.rectangle = (*self.pos, *self.size)

    def bind_window(self, window):
        """绑定窗口：把窗口已有 memo 显示到便签。"""
        self.target_window = window
        self.text.text = window.memo if window else ""

    def _on_text(self, instance, value):
        """实时写回窗口对象；保存由主程序触发 storage.save。"""
        if self.target_window is not None:
            self.target_window.memo = value
