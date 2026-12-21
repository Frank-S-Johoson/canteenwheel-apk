# -*- coding: utf-8 -*-
"""favorite_editor.py —— 已收藏窗口的独立编辑列表（支持逐条删除 / 清空）。"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.metrics import dp, sp
from kivy.graphics import Color, RoundedRectangle

from core.data_source import all_windows


class FavoriteRow(BoxLayout):
    """一行：窗口标识 + 删除按钮 + 已有菜品 + 备注输入。"""

    def __init__(self, window_obj, on_delete=None, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None,
                         height=dp(124), spacing=dp(4),
                         padding=[dp(6), dp(6)], **kwargs)
        self.window_obj = window_obj
        self.on_delete = on_delete
        with self.canvas.before:
            Color(1, 1, 1, 0.82)
            self._bg = RoundedRectangle(radius=[dp(10)])
        self.bind(pos=self._update, size=self._update)

        head = BoxLayout(orientation="horizontal", size_hint_y=None,
                         height=dp(26), spacing=dp(6))
        name_label = Label(
            text=window_obj.label(), halign="left", valign="middle",
            font_size=sp(13), bold=True, color=(0, 0.25, 0.51, 1),
        )
        head.add_widget(name_label)
        head.bind(size=lambda *_: setattr(
            name_label, "text_size", (max(dp(60), head.width - dp(76)), None)))
        del_btn = Button(
            text="删除", font_size=sp(12), size_hint=(None, 1), width=dp(64),
            background_color=(175/255.0, 33/255.0, 37/255.0, 0.85),
        )
        del_btn.bind(on_press=self._delete)
        head.add_widget(del_btn)
        self.add_widget(head)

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

    def _delete(self, *args):
        if self.on_delete:
            self.on_delete(self.window_obj, self)


class FavoriteEditor(BoxLayout):
    """收藏窗口编辑面板，可放进 Popup；支持逐条删除与一键清空收藏列表。"""

    def __init__(self, screen, on_close=None, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(8),
                         padding=[dp(10), dp(10)], **kwargs)
        self.screen = screen
        self.on_close = on_close

        self.add_widget(Label(
            text="已收藏窗口 · 查看 / 编辑 / 删除", size_hint_y=None, height=dp(34),
            font_size=sp(17), bold=True, color=(175/255, 33/255, 37/255, 1),
        ))
        self.scroll = ScrollView(size_hint=(1, 1))
        self.box = BoxLayout(orientation="vertical", size_hint_y=None,
                             spacing=dp(8))
        self.box.bind(minimum_height=self.box.setter("height"))
        self.scroll.add_widget(self.box)
        self.add_widget(self.scroll)
        self._rebuild()

        btn_bar = BoxLayout(orientation="horizontal", size_hint_y=None,
                            height=dp(46), spacing=dp(8))
        clear_btn = Button(text="清空收藏", font_size=sp(14),
                           background_color=(175/255.0, 33/255.0, 37/255.0, 0.9))
        clear_btn.bind(on_press=self._clear_all)
        btn_bar.add_widget(clear_btn)
        close_btn = Button(text="完成", font_size=sp(14),
                           background_color=(0, 65/255, 130/255, 1))
        close_btn.bind(on_press=self._close)
        btn_bar.add_widget(close_btn)
        self.add_widget(btn_bar)

    def _favorites(self):
        return [w for w in all_windows(self.screen.canteens) if w.is_favorite]

    def _rebuild(self):
        self.box.clear_widgets()
        favorites = self._favorites()
        if not favorites:
            self.box.add_widget(Label(
                text="收藏列表为空。\n抽取后点「收藏/取消当前窗口」即可加入。",
                size_hint_y=None, height=dp(90), font_size=sp(14),
            ))
        else:
            for w in favorites:
                self.box.add_widget(FavoriteRow(w, on_delete=self._remove_one))
        self.scroll.scroll_y = 1

    def _sync(self):
        self.screen._refresh_favorite_list()
        self.screen._update_fav_button_text()
        self.screen.save_state()

    def _remove_one(self, window_obj, row):
        window_obj.is_favorite = False
        self.box.remove_widget(row)
        if not self._favorites():
            self._rebuild()
        self._sync()
        self.screen.status = f"已移出收藏：{window_obj.label()}"

    def _clear_all(self, *args):
        favorites = self._favorites()
        if not favorites:
            self.screen.status = "收藏列表本来就是空的"
            return
        for w in favorites:
            w.is_favorite = False
        self._rebuild()
        self._sync()
        self.screen.status = f"已清空收藏列表（{len(favorites)} 项）"

    def _close(self, *args):
        self.screen.save_state()
        if self.on_close:
            self.on_close()
