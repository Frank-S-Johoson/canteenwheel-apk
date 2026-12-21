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
from kivy.properties import StringProperty, ListProperty, ObjectProperty
from kivy.resources import resource_add_path
from kivy.utils import platform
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
        self._apply_mode_label()

        # 三处默认贴图：主页壁纸(图1)、小贴士(图2)、侧边栏(图3)
        # 均为 cover 等比缩放居中裁剪，在 KV 里统一用 fit_mode 处理
        self.wallpaper_source = _asset("wallpaper.jpg")
        self.tip_bg_source = _asset("tip_bg.jpg")
        self.side_bg_source = _asset("side_bg.jpg")

        # 用户保存过的背景优先覆盖主页壁纸
        self.background_path = state.get("background", "")
        if self.background_path and os.path.exists(self.background_path):
            self.ids.bg.source = self.background_path

        self.tips = generate_tips(99)
        self._tip_index = 0
        self._tip_timer = None
        self._fav_popup = None

        self._refresh_favorite_list()
        self._bind_current_window()
        Clock.schedule_once(lambda dt: self._show_next_tip(), 0)
        self._tip_timer = Clock.schedule_interval(lambda dt: self._show_next_tip(), 6)

    # ------------------------------------------------------------------
    # 抽取
    # ------------------------------------------------------------------
    def do_draw(self):
        window, path = self.drawer.draw_with_path()
        if window is None:
            self.status = "收藏精选模式下暂无收藏窗口，请先收藏一些窗口或切换模式"
            return
        self.status = "抽取中…"
        self.result_text = "？"
        self.ids.tarot_stage.play_draw(
            window, path, on_complete=lambda: self._on_draw_done(window)
        )

    def _on_draw_done(self, window):
        self.current_window = window
        self.result_text = window.label()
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

    def toggle_favorite_window(self):
        w = self.current_window
        if w is None:
            self.status = "请先抽取一个窗口"
            return
        w.is_favorite = not w.is_favorite
        self.status = "已收藏窗口" if w.is_favorite else "已取消收藏"
        self._refresh_favorite_list()
        self.save_state()

    def open_favorites(self):
        """已收藏窗口的独立编辑入口。"""
        editor = FavoriteEditor(self, on_close=self._close_favorites)
        self._fav_popup = Popup(
            title="收藏窗口 · 备注编辑", content=editor,
            size_hint=(0.92, 0.82),
        )
        self._fav_popup.open()

    def _close_favorites(self):
        self._refresh_favorite_list()
        if self._fav_popup:
            self._fav_popup.dismiss()
        self._fav_popup = None

    def _refresh_favorite_list(self):
        self.favorite_windows = [
            w.label() for w in all_windows(self.canteens) if w.is_favorite
        ]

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
    # 保存 / 背景 / 小贴士
    # ------------------------------------------------------------------
    def save_state(self):
        self.storage.save(self.canteens, self.drawer.mode, self.background_path)

    def load_state(self):
        state = self.storage.load(self.canteens)
        self.drawer.set_mode(state.get("mode", MODE_RANDOM))
        self._apply_mode_label()
        self._refresh_favorite_list()
        self.status = "已从本地加载状态"

    def change_background(self):
        """
        申请相册权限并直接打开系统相册 / 文件选择器。

        修复 v1.0.3 的误报：p4a 的 `android.activity` 模块并没有
        `startActivityForResult`，调用它会抛 AttributeError，被外层
        try/except 捕获后被错误提示成"相册功能仅在安卓设备可用"。
        正确做法是用 `android.mActivity`（真实 Activity）启动 Intent。

        另外权限申请单独隔离：ACTION_PICK / ACTION_OPEN_DOCUMENT 返回的
        content:// Uri 自带临时读权限，本身不依赖 READ 权限；
        READ_EXTERNAL_STORAGE 在 Android 13+ 会被系统直接拒绝，
        绝不能用 all(grants) 或让权限异常阻断打开相册。
        """
        if platform != "android":
            self.status = "换背景需在安卓设备上使用（桌面端仅预览）"
            return

        try:
            self._bind_picker_once()
        except Exception as exc:
            self.status = f"绑定相册回调失败：{type(exc).__name__}: {exc}"
            return

        # 权限照申请，但失败/被拒绝都不影响后续打开相册
        try:
            from android.permissions import request_permissions, Permission
            request_permissions(
                [Permission.READ_MEDIA_IMAGES], self._on_permission_result
            )
        except Exception as exc:
            self.status = f"权限申请跳过（不影响选图）：{type(exc).__name__}"

        try:
            self._open_gallery()
            self.status = "正在打开相册…"
        except Exception as exc:
            self.status = f"打开相册失败：{type(exc).__name__}: {exc}"

    def _bind_picker_once(self):
        from android import activity
        try:
            activity.unbind(on_activity_result=self._on_pick_result)
        except Exception:
            pass
        activity.bind(on_activity_result=self._on_pick_result)

    def _on_permission_result(self, permissions, grants):
        # 不再因部分权限被系统拒绝而拦截相册；仅记录，不影响打开
        pass

    def _activity(self):
        """拿到真实的 Android Activity，用于 startActivityForResult。"""
        from jnius import autoclass
        try:
            from android import mActivity
            if mActivity is not None:
                return mActivity
        except Exception:
            pass
        return autoclass("org.kivy.android.PythonActivity").mActivity

    def _open_gallery(self):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        act = self._activity()

        # 优先系统相册；部分国产 ROM 相册入口受限时退回 SAF 文件选择器
        try:
            intent = Intent(Intent.ACTION_PICK)
            intent.setType("image/*")
            act.startActivityForResult(intent, 1001)
        except Exception:
            intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            intent.addCategory(Intent.CATEGORY_OPENABLE)
            intent.setType("image/*")
            act.startActivityForResult(intent, 1001)

    def _on_pick_result(self, requestCode, resultCode, intent):
        if requestCode != 1001 or resultCode != -1 or intent is None:
            return
        try:
            from jnius import autoclass
            uri = intent.getData()
            context = self._activity()
            out = os.path.join(App.get_running_app().user_data_dir,
                               "bg_selected.png")

            # 首选：通过 ContentResolver 打开流 -> Bitmap 解码 -> 存到应用私有目录。
            # 这样不依赖已被废弃的 MediaStore _data 列，也不需要存储权限。
            stream = context.getContentResolver().openInputStream(uri)
            if stream is not None:
                BitmapFactory = autoclass("android.graphics.BitmapFactory")
                Options = autoclass("android.graphics.BitmapFactory$Options")
                opt = Options()
                opt.inSampleSize = 2          # 降采样，避免大图 OOM
                bitmap = BitmapFactory.decodeStream(stream, None, opt)
                stream.close()
                if bitmap is not None:
                    CompressFormat = autoclass(
                        "android.graphics.Bitmap$CompressFormat"
                    )
                    fos = autoclass("java.io.FileOutputStream")(out)
                    bitmap.compress(CompressFormat.PNG, 90, fos)
                    fos.flush()
                    fos.close()
                    bitmap.recycle()
                    self._apply_background(out)
                    return

            # 兜底：老设备可查询 _data 列得到真实路径
            cursor = context.getContentResolver().query(
                uri, ["_data"], None, None, None
            )
            if cursor and cursor.moveToFirst():
                path = cursor.getString(cursor.getColumnIndex("_data"))
                cursor.close()
                if path and os.path.exists(path):
                    self._apply_background(path)
                    return
            self.status = "未能读取所选图片，请换一张试试"
        except Exception as exc:
            self.status = f"读取图片失败：{exc}"

    def _apply_background(self, path):
        self.background_path = path
        self.ids.bg.source = path
        self.storage.save(self.canteens, self.drawer.mode, path)
        self.status = "主页背景已更换"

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
