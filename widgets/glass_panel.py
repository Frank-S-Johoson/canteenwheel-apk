"""
glass_panel.py —— iOS 毛玻璃质感面板（仿真实现）

Kivy 无原生毛玻璃/背景模糊 API，这里用三层叠加仿真：
  1) 阴影层：向下偏移的半透明黑圆角矩形 -> 悬浮感
  2) 玻璃层：白色低透明度圆角矩形     -> 雾化底色
  3) 高光描边：近白色圆角线框         -> 玻璃边缘反光

优点：零依赖、跨平台、安卓端帧率友好，符合"仅离线 APK"约束。
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.properties import ListProperty, NumericProperty
from kivy.metrics import dp

from core.theme import GLASS_FILL, GLASS_BORDER, GLASS_SHADOW, GLASS_RADIUS


class GlassPanel(BoxLayout):
    """带毛玻璃仿真背景的容器，可直接当普通 BoxLayout 使用。"""
    fill_color = ListProperty(GLASS_FILL)
    border_color = ListProperty(GLASS_BORDER)
    shadow_color = ListProperty(GLASS_SHADOW)
    radius = NumericProperty(GLASS_RADIUS)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.canvas.before.clear()
        with self.canvas.before:
            # 1) 阴影
            Color(*self.shadow_color)
            self._shadow = RoundedRectangle(
                radius=[dp(self.radius)])
            # 2) 玻璃底色
            Color(*self.fill_color)
            self._glass = RoundedRectangle(
                radius=[dp(self.radius)])
            # 3) 高光描边
            Color(*self.border_color)
            self._border = Line(width=1.2, radius=[dp(self.radius)])
        self.bind(pos=self._update, size=self._update)
        self._update()

    def _update(self, *args):
        x, y = self.pos
        w, h = self.size
        off = dp(4)
        self._shadow.pos = (x + dp(2), y - off)
        self._shadow.size = (w, h)
        self._glass.pos = (x, y)
        self._glass.size = (w, h)
        self._border.rectangle = (x, y, w, h)
