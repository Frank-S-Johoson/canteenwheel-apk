[app]

# 应用标题（安装到手机后显示的名称）
title = 食堂吃什么·塔罗转盘

# 包名与域名（打包 APK 的唯一标识，可自行修改）
package.name = canteenwheel
package.domain = org.xidian.aihomework

# 源码目录与需要一起打包的资源扩展名
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,ttf,otf,json
source.exclude_exts = spec
# 如需把 assets 整个目录打进包，确认上面的扩展名已覆盖字体/图片

# 版本
version = 1.1.2

# Python / Kivy 依赖（离线打包全部本地计算，无网络库）
# 注意：不要写 "android"！p4a 没有名为 android 的 recipe。
# 相册选图用到的 android.activity / jnius 由 pyjnius 提供，kivy 已间接依赖它，
# 若强行把 android 列为 requirement 会导致依赖图解析失败（构建在 debug 阶段退出）。
requirements = python3,kivy

# 固定 python-for-android 稳定版：最新版默认 Python 3.14，其 venv 内置 pip
# 与 p4a 的构建脚本不兼容（capture_logging 导入失败）。v2024.01.21 使用
# Python 3.11.5 + Kivy 2.3.0，是久经考验的组合。
p4a.branch = v2024.01.21

# 入口文件
source.main = main.py

# 屏幕方向：竖屏（手机自适应）
orientation = portrait

# 安卓 API / NDK（用 python-for-android 久经考验的稳定组合，避免编译期失败）
# API 33 + NDK 25b 是当前 p4a 最成熟稳定的组合，兼容性优于 34
android.api = 33
android.minapi = 21
android.ndk = 25b
# 固定 BUILD-TOOLS 为稳定版：默认会去装尚不存在的 38.0.0rc2 预览包，
# 导致 aidl 缺失、构建在 SDK 阶段直接失败。33.0.2 与 API 33 配套。
android.build_tools_version = 33.0.2
# 自动接受 Android SDK 许可，避免云端构建卡在交互式确认
android.accept_sdk_license = True

# 权限：读取相册图片作为主页背景
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES

# 应用图标（构建期由 assets/icon.png.b64 解码还原，512x512 PNG）
icon.filename = %(source.dir)s/assets/icon.png

# 是否请求全屏
fullscreen = 0

# 日志级别
log_level = 2

[buildozer]
log_level = 2
warn_on_root = 1
