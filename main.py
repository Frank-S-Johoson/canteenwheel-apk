# -*- coding: utf-8 -*-
"""
main.py —— 应用入口与业务编排（CanteenWheel / 食堂吃什么·塔罗转盘）

人工智能导论大作业
=====================================================================
职责：把 core（数据/算法/存储）与 widgets（塔罗牌/毛玻璃/便签）串起来，
      处理所有交互事件。界面布局写在 views/main.kv。

运行：
    桌面预览：python main.py
    安卓打包：见 README.md 与 buildozer.spec（Kivy + Buildozer，离线）

首次启动：data_source 生成"3 食堂 × 2 层 × 30 窗口"空骨架，
          不填充任何预设菜品；菜品/窗口名称等待用户提供后填入 data_source.py。
"""

import os
import random
import uuid

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import StringProperty, ListProperty, ObjectProperty
from kivy.resources import resource_add_path
from kivy.uix.boxlayout import BoxLayout

from core.data_source import build_canteens, all_windows
from core.drawer import Drawer, MODE_RANDOM, MODE_FAVORITE, MODE_LABELS
from core.storage import Storage
from core.tips import generate_tips
from core.models import Dish
from widgets.tarot_card import TarotStage
from widgets.glass_panel import GlassPanel
from widgets.note_pad import NotePad


def _register_cjk_font():
    """注册随包中文字体，避免安卓默认 Roboto 不含汉字导致中文显示成方框。"""
    here = os.path.dirname(os.path.abspath(__file__))
    font_dir = os.path.join(here, "assets", "fonts")
    resource_add_path(font_dir)
    font_file = "NotoSansCJKsc-Regular.otf"
    if not os.path.exists(os.path.join(font_dir, font_file)):
        # 桌面预览未放字体时保持 Kivy 默认行为；APK 构建期会自动下载该字体
        return
    LabelBase.register(
        name="Roboto",
        fn_regular=font_file,
        fn_bold=font_file,
        fn_italic=font_file,
        fn_bolditalic=font_file,
    )


_register_cjk_font()

# 把自定义控件注册进 Kivy Factory，KV 文件中才能直接用这些标签
Factory.register("TarotStage", cls=TarotStage)
Factory.register("GlassPanel", cls=GlassPanel)
Factory.register("NotePad", cls=NotePad)


class MainScreen(BoxLayout):
    """主界面控制器，对应 views/main.kv 中的 <MainScreen> 规则。"""

    status = StringProperty("准备就绪 · 点击中间按钮开始抽取")
    mode_label = StringProperty(MODE_LABELS[MODE_RANDOM])
    result_text = StringProperty("？")
    dish_names = ListProperty([])          # 当前窗口备注菜品列表（供右侧列表显示）
    favorite_windows = ListProperty([])    # 已收藏窗口文案列表
    tip_text = StringProperty("")
    current_window = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.canteens = build_canteens()
        self.drawer = Drawer(self.canteens)
        self.storage = Storage(App.get_running_app().user_data_dir)

        # 恢复本地持久化状态
        state = self.storage.load(self.canteens)
        self.drawer.set_mode(state.get("mode", MODE_RANDOM))
        self._apply_mode_label()
        self.background_path = state.get("background", "")
        if self.background_path and os.path.exists(self.background_path):
            self.ids.bg.source = self.background_path

        # 健康小贴士：自动生成 99 条，启动时自动轮播
        self.tips = generate_tips(99)
        self._tip_index = 0
        self._tip_timer = None

        self._refresh_favorite_list()
        self._bind_current_window()
        # MainScreen 是 BoxLayout 而非 Screen：用 schedule_once 在首帧后启动轮播
        Clock.schedule_once(lambda dt: self._show_next_tip(), 0)
        self._tip_timer = Clock.schedule_interval(lambda dt: self._show_next_tip(), 6)

    # ------------------------------------------------------------------
    # 抽取
    # ------------------------------------------------------------------
    def do_draw(self):
        """点击抽取按钮：播放"团成一团再展开"动画，落定后显示结果。"""
        window, path = self.drawer.draw_with_path()
        if window is None:
            self.status = "收藏精选模式下暂无收藏窗口，请先收藏一些窗口或切换模式"
            return
        self.status = "抽取中…"
        stage = self.ids.tarot_stage
        stage.show_card(window, path)
        stage.play_bunch_unfold(on_complete=lambda: self._on_draw_done(window))

    def _on_draw_done(self, window):
        self.current_window = window
        self.result_text = window.label()
        self.dish_names = [d.name for d in window.note_dishes]
        self.status = "抽取完成 · 可在右侧为该窗口备注菜品或写便签"
        self._bind_current_window()
        self.save_state()

    def _bind_current_window(self):
        """把便签控件绑定到当前窗口。"""
        pad = self.ids.note_pad
        if pad is not None:
            pad.bind_window(self.current_window)

    # ------------------------------------------------------------------
    # 模式切换
    # ------------------------------------------------------------------
    def toggle_mode(self):
        """在纯随机 / 收藏精选之间切换。"""
        new_mode = MODE_FAVORITE if self.drawer.mode == MODE_RANDOM else MODE_RANDOM
        self.drawer.set_mode(new_mode)
        self._apply_mode_label()
        self.save_state()
        self.status = f"已切换：{self.mode_label}"

    def _apply_mode_label(self):
        self.mode_label = MODE_LABELS.get(self.drawer.mode, MODE_LABELS[MODE_RANDOM])

    # ------------------------------------------------------------------
    # 收藏：窗口 / 菜品
    # ------------------------------------------------------------------
    def toggle_favorite_window(self):
        """收藏/取消收藏当前抽中的窗口。"""
        w = self.current_window
        if w is None:
            self.status = "请先抽取一个窗口"
            return
        w.is_favorite = not w.is_favorite
        self.status = ("已收藏窗口" if w.is_favorite else "已取消收藏")
        self._refresh_favorite_list()
        self.save_state()

    def toggle_favorite_dish(self, dish_name):
        """收藏/取消收藏某个菜品（按名称在全局菜品中查找）。"""
        for w in all_windows(self.canteens):
            for d in w.note_dishes:
                if d.name == dish_name:
                    d.is_favorite = not d.is_favorite
                    self.save_state()
                    self.status = ("已收藏菜品" if d.is_favorite else "已取消收藏菜品")
                    return

    def _refresh_favorite_list(self):
        self.favorite_windows = [
            w.label() for w in all_windows(self.canteens) if w.is_favorite
        ]

    # ------------------------------------------------------------------
    # 菜品管理：新增 / 删除（自定义菜品）
    # ------------------------------------------------------------------
    def add_dish(self):
        """给当前窗口新增一个自定义菜品（名称来自输入框）。"""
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
        """删除当前窗口最后一个菜品（简化版：也可扩展为按选择删除）。"""
        w = self.current_window
        if w is None or not w.note_dishes:
            self.status = "当前窗口没有可删除的菜品"
            return
        removed = w.note_dishes.pop()
        self.dish_names = [d.name for d in w.note_dishes]
        self.status = f"已删除菜品：{removed.name}"
        self.save_state()

    # ------------------------------------------------------------------
    # 保存 / 加载 / 背景
    # ------------------------------------------------------------------
    def save_state(self):
        path = self.storage.save(self.canteens, self.drawer.mode, self.background_path)
        self.status = "状态已保存到本地"

    def load_state(self):
        state = self.storage.load(self.canteens)
        self.drawer.set_mode(state.get("mode", MODE_RANDOM))
        self._apply_mode_label()
        self._refresh_favorite_list()
        self.status = "已从本地加载状态"

    def change_background(self):
        """
        调取手机相册图片作为主页背景。
        Buildozer 需声明存储权限（见 buildozer.spec）。
        这里用 Android Intent（ACTION_PICK）选图；桌面环境回退到提示。
        """
        try:
            from android import activity
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            intent = Intent(Intent.ACTION_PICK)
            intent.setType("image/*")
            activity.bind(on_activity_result=self._on_pick_result)
            activity.startActivityForResult(intent, 1001)
        except Exception:
            # 桌面预览：允许直接输入图片路径（KV 中 bg_path_input）
            path = getattr(self.ids, "bg_path_input", None)
            if path and path.text.strip() and os.path.exists(path.text.strip()):
                self._apply_background(path.text.strip())
            else:
                self.status = "桌面环境请在背景路径框输入本地图片路径；安卓端将打开相册"

    def _on_pick_result(self, requestCode, resultCode, intent):
        """Android 相册选图回调：解析 Uri -> 真实路径。"""
        if resultCode != -1:  # Activity.RESULT_OK
            return
        try:
            from jnius import autoclass
            uri = intent.getData()
            Cursor = autoclass("android.database.Cursor")
            projection = ["_data"]
            cursor = autoclass("android.content.ContentResolver")  # noqa: F841
            context = autoclass("org.kivy.android.PythonActivity").mActivity
            cursor = context.getContentResolver().query(uri, projection, None, None, None)
            if cursor and cursor.moveToFirst():
                idx = cursor.getColumnIndex("_data")
                path = cursor.getString(idx)
                cursor.close()
                self._apply_background(path)
        except Exception as exc:
            self.status = f"读取图片失败：{exc}"

    def _apply_background(self, path):
        self.background_path = path
        self.ids.bg.source = path
        self.save_state()
        self.status = "主页背景已更换"

    # ------------------------------------------------------------------
    # 小贴士轮播
    # ------------------------------------------------------------------
    def _show_next_tip(self):
        if not self.tips:
            return
        self.tip_text = self.tips[self._tip_index % len(self.tips)]
        self._tip_index += 1


class CanteenWheelApp(App):
    """Kivy 应用类：负责构建根界面。"""

    def build(self):
        self.title = "食堂吃什么 · 塔罗转盘（西电）"
        # KV 文件在 views/ 子目录，需显式加载（Kivy 默认只自动加载同名同目录 kv）
        here = os.path.dirname(os.path.abspath(__file__))
        Builder.load_file(os.path.join(here, "views", "main.kv"))
        return MainScreen()


if __name__ == "__main__":
    CanteenWheelApp().run()
