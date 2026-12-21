# -*- coding: utf-8 -*-
"""
main.py —— 应用入口与业务编排（CanteenWheel / 食堂吃什么·塔罗转盘）
"""

import os
import uuid

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import (StringProperty, ListProperty, ObjectProperty,
                             BooleanProperty)
from kivy.resources import resource_add_path
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.popup import Popup

from core.data_source import build_canteens, all_windows
from core.drawer import Drawer, MODE_RANDOM, MODE_FAVORITE, MODE_LABELS
from core.storage import Storage
from core.tips import generate_tips
from core.models import Dish
from widgets.tarot_card import TarotStage
from widgets.glass_panel import GlassPanel
from widgets.note_pad import NotePad
from widgets.favorite_editor import FavoriteEditor


def _app_dir():
    return os.path.dirname(os.path.abspath(__file__))


def _asset(name):
    """随包资源绝对路径；不存在时返回空串（KV 里 Image 会自动隐藏）。"""
    path = os.path.join(_app_dir(), "assets", name)
    return path if os.path.exists(path) else ""


def _register_cjk_font():
    """注册随包中文字体，避免安卓默认 Roboto 不含汉字导致中文显示成方框。"""
    font_dir = os.path.join(_app_dir(), "assets", "fonts")
    resource_add_path(font_dir)
    font_file = "NotoSansCJKsc-Regular.otf"
    if not os.path.exists(os.path.join(font_dir, font_file)):
        return
    LabelBase.register(
        name="Roboto",
        fn_regular=font_file,
        fn_bold=font_file,
        fn_italic=font_file,
        fn_bolditalic=font_file,
    )


_register_cjk_font()

Factory.register("TarotStage", cls=TarotStage)
Factory.register("GlassPanel", cls=GlassPanel)
Factory.register("NotePad", cls=NotePad)
Factory.register("FavoriteEditor", cls=FavoriteEditor)


class MainScreen(FloatLayout):
    """主界面：FloatLayout 根，背景图不参与布局，内容不会再被挤下去。"""

    status = StringProperty("准备就绪 · 点击抽取按钮开始")
    mode_label = StringProperty(MODE_LABELS[MODE_RANDOM])
    result_text = StringProperty("？")
    fav_button_text = StringProperty("收藏/取消当前窗口")
    drawing = BooleanProperty(False)   # 抽取期间锁住按钮，防止高频点击重入
    canteen_filter = StringProperty("")
    dish_names = ListProperty([])
    favorite_windows = ListProperty([])
    tip_text = StringProperty("")
    wallpaper_source = StringProperty("")
    tip_bg_source = StringProperty("")
    side_bg_source = StringProperty("")
    current_window = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.canteens = build_canteens()
        self.drawer = Drawer(self.canteens)
        self.storage = Storage(App.get_running_app().user_data_dir)

        state = self.storage.load(self.canteens)
        self.drawer.set_mode(state.get("mode", MODE_RANDOM))
        self.drawer.set_canteen_filter(state.get("canteen_filter", ""))
        self.canteen_filter = self.drawer.canteen_filter
        self._apply_mode_label()

        # 定死的三处默认贴图：主页壁纸(图1)、小贴士(图2)、侧边栏(图3)
        # 均为 cover 等比缩放居中裁剪，在 KV 里统一用 fit_mode 处理；
        # 换背景功能已阉割，不再读取 state 里残留的 background 路径。
        self.wallpaper_source = _asset("wallpaper.jpg")
        self.tip_bg_source = _asset("tip_bg.jpg")
        self.side_bg_source = _asset("side_bg.jpg")

        self.tips = generate_tips(99)
        self._tip_index = 0
        self._tip_timer = None
        self._fav_popup = None
        self._draw_timeout = None

        self._refresh_favorite_list()
        self._update_fav_button_text()
        self._bind_current_window()
        Clock.schedule_once(lambda dt: self._show_next_tip(), 0)
        self._tip_timer = Clock.schedule_interval(lambda dt: self._show_next_tip(), 6)

    # ------------------------------------------------------------------
    # 抽取
    # ------------------------------------------------------------------
    def do_draw(self):
        # 高频点击防护：动画未结束前直接忽略后续点击
        if self.drawing or self.ids.tarot_stage._animating:
            self.status = "抽取进行中，请稍候…"
            return
        window, path = self.drawer.draw_with_path()
        if window is None:
            scope = self.drawer.canteen_filter or "全部食堂"
            self.status = f"{scope}范围内暂无可抽取窗口，请切换食堂范围或抽取模式"
            return
        self.drawing = True
        self.status = "抽取中…"
        self.result_text = "？"
        started = self.ids.tarot_stage.play_draw(
            window, path, on_complete=lambda: self._on_draw_done(window)
        )
        if not started:
            self.drawing = False
            self.status = "抽取进行中，请稍候…"
            return
        # 兜底：动画异常没有回调时强制解锁，避免按钮永久失效
        self._cancel_draw_timeout()
        self._draw_timeout = Clock.schedule_once(
            lambda dt: self._force_unlock(), 4.0
        )

    def _cancel_draw_timeout(self):
        if self._draw_timeout is not None:
            try:
                self._draw_timeout.cancel()
            except Exception:
                pass
            self._draw_timeout = None

    def _force_unlock(self):
        self._draw_timeout = None
        if self.drawing:
            self.drawing = False
            self.status = "抽取已重置，可再次抽取"

    def _on_draw_done(self, window):
        self.drawing = False
        self._cancel_draw_timeout()
        self.current_window = window
        self.result_text = window.label()
        self._update_fav_button_text()
        self.dish_names = [d.name for d in window.note_dishes]
        self.status = "抽取完成 · 可在右侧备注菜品或写便签"
        self._bind_current_window()
        self.save_state()

    def _bind_current_window(self):
        pad = self.ids.note_pad
        if pad is not None:
            pad.bind_window(self.current_window)

    # ------------------------------------------------------------------
    # 模式 / 收藏
    # ------------------------------------------------------------------
    def toggle_mode(self):
        new_mode = MODE_FAVORITE if self.drawer.mode == MODE_RANDOM else MODE_RANDOM
        self.drawer.set_mode(new_mode)
        self._apply_mode_label()
        self.save_state()
        self.status = f"已切换：{self.mode_label}"

    def _apply_mode_label(self):
        self.mode_label = MODE_LABELS.get(self.drawer.mode, MODE_LABELS[MODE_RANDOM])

    # ------------------------------------------------------------------
    # 食堂范围限定（不限制 / 三选一）
    # ------------------------------------------------------------------
    def set_canteen_filter(self, name):
        self.drawer.set_canteen_filter(name)
        self.canteen_filter = self.drawer.canteen_filter
        label = self.canteen_filter or "全部食堂"
        self.status = f"抽取范围：{label}（{self.mode_label}）"
        self.save_state()

    def toggle_favorite_window(self):
        w = self.current_window
        if w is None:
            self.status = "请先抽取一个窗口"
            return
        w.is_favorite = not w.is_favorite
        self.status = "已收藏窗口" if w.is_favorite else "已取消收藏"
        self._refresh_favorite_list()
        self._update_fav_button_text()
        self.save_state()

    def open_favorites(self):
        """已收藏窗口的独立编辑入口。"""
        editor = FavoriteEditor(self, on_close=self._close_favorites)
        self._fav_popup = Popup(
            title="收藏窗口 · 查看 / 编辑 / 删除", content=editor,
            size_hint=(0.92, 0.82),
        )
        self._fav_popup.open()

    def _close_favorites(self):
        self._refresh_favorite_list()
        self._update_fav_button_text()
        if self._fav_popup:
            self._fav_popup.dismiss()
        self._fav_popup = None

    def _refresh_favorite_list(self):
        self.favorite_windows = [
            w.label() for w in all_windows(self.canteens) if w.is_favorite
        ]

    def _update_fav_button_text(self):
        """按钮文案随当前窗口收藏状态变化：初始为通用文案，抽取后二选一。"""
        w = self.current_window
        if w is None:
            self.fav_button_text = "收藏/取消当前窗口"
        else:
            self.fav_button_text = "取消当前窗口" if w.is_favorite else "收藏当前窗口"

    # ------------------------------------------------------------------
    # 菜品
    # ------------------------------------------------------------------
    def add_dish(self):
        w = self.current_window
        if w is None:
            self.status = "请先抽取一个窗口"
            return
        name = self.ids.dish_input.text.strip()
        if not name:
            self.status = "请输入菜品名称"
            return
        w.note_dishes.append(Dish(id=str(uuid.uuid4())[:8], name=name, tags="自定义"))
        self.ids.dish_input.text = ""
        self.dish_names = [d.name for d in w.note_dishes]
        self.status = f"已新增菜品：{name}"
        self.save_state()

    def delete_dish(self):
        w = self.current_window
        if w is None or not w.note_dishes:
            self.status = "当前窗口没有可删除的菜品"
            return
        removed = w.note_dishes.pop()
        self.dish_names = [d.name for d in w.note_dishes]
        self.status = f"已删除菜品：{removed.name}"
        self.save_state()

    # ------------------------------------------------------------------
    # 保存 / 小贴士
    # ------------------------------------------------------------------
    def save_state(self):
        self.storage.save(self.canteens, self.drawer.mode, "",
                          self.drawer.canteen_filter)

    def load_state(self):
        state = self.storage.load(self.canteens)
        self.drawer.set_mode(state.get("mode", MODE_RANDOM))
        self.drawer.set_canteen_filter(state.get("canteen_filter", ""))
        self.canteen_filter = self.drawer.canteen_filter
        self._apply_mode_label()
        self._refresh_favorite_list()
        self._update_fav_button_text()
        self.status = "已从本地加载状态"

    def _show_next_tip(self):
        if not self.tips:
            return
        self.tip_text = self.tips[self._tip_index % len(self.tips)]
        self._tip_index += 1


class CanteenWheelApp(App):
    def build(self):
        self.title = "食堂吃什么 · 塔罗转盘（西电）"
        here = _app_dir()
        Builder.load_file(os.path.join(here, "views", "main.kv"))
        return MainScreen()


if __name__ == "__main__":
    CanteenWheelApp().run()
