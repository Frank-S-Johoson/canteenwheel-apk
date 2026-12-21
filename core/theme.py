# -*- coding: utf-8 -*-
"""
theme.py —— 全局主题与配色（西电红 / 西电蓝 + iOS 毛玻璃仿真参数）

数据来源：西安电子科技大学章程与 VI 系统标准色
  西电红  RGB(175, 33, 37)   CMYK C0 M100 Y100 K20   Pantone S88-1CVS
  西电蓝  RGB(  0, 65,130)   CMYK C100 M70 Y0 K10   Pantone S197-1CVS

设计说明：
  本项目所有颜色以 0~1 的 RGBA 元组表示（Kivy 颜色规范）。
  "iOS 毛玻璃质感"通过半透明面板 + 高光描边 + 柔和阴影仿真实现，
  避免引入额外的模糊着色器依赖，保证离线 APK 体积与低端机帧率。
"""

# ---------- 品牌主色 ----------
def _rgba(r, g, b, a=1.0):
    """把 0~255 的 RGB 转为 Kivy 使用的 0~1 RGBA 元组。"""
    return (r / 255.0, g / 255.0, b / 255.0, a)

XIDIAN_RED = _rgba(175, 33, 37)     # 西电红 #AF2125
XIDIAN_BLUE = _rgba(0, 65, 130)     # 西电蓝 #004182

# ---------- 派生色 ----------
XIDIAN_RED_DARK = _rgba(128, 22, 26)
XIDIAN_BLUE_DARK = _rgba(0, 42, 86)
XIDIAN_RED_LIGHT = _rgba(175, 33, 37, 0.18)
XIDIAN_BLUE_LIGHT = _rgba(0, 65, 130, 0.18)
WHITE = (1, 1, 1, 1)
TEXT_DARK = _rgba(28, 32, 40)
TEXT_LIGHT = (1, 1, 1, 0.95)
TEXT_MUTED = (0.55, 0.58, 0.64, 1)

# ---------- 毛玻璃仿真参数 ----------
# 面板底色：白色低透明度，叠加在背景上形成"雾化"效果
GLASS_FILL = (1, 1, 1, 0.30)
# 面板描边：接近白色，模拟玻璃边缘高光
GLASS_BORDER = (1, 1, 1, 0.55)
# 面板阴影：柔和深色，制造悬浮层次
GLASS_SHADOW = (0, 0, 0, 0.18)
# 圆角半径（dp）
GLASS_RADIUS = 18

# ---------- 品牌渐变（用于顶部条 / 抽取按钮）----------
BRAND_GRADIENT_STOPS = [XIDIAN_RED, XIDIAN_BLUE]

# ---------- 扑克牌数字艺术字配置 ----------
# 说明：数字使用扑克牌风格字体（如 "Pokemon" / "Card" 类字体），
# 汉字使用适配风格的中文字体。字体文件放入 assets/fonts/ 后，
# 在 core.config.FONT_CARD / FONT_CN 中填写文件名即可生效。
CARD_SUIT_SYMBOLS = ["♠", "♥", "♦", "♣"]
CARD_RANK_POOL = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
