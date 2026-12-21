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
version = 1.0.0

# Python / Kivy 依赖（离线打包全部本地计算，无网络库）
# android: 相册选图所需的 android.activity / jnius 模块（由 p4a 提供）
requirements = python3,kivy,android

# 入口文件
source.main = main.py

# 屏幕方向：竖屏（手机自适应）
orientation = portrait

# 安卓 API / NDK（用 python-for-android 久经考验的稳定组合，避免编译期失败）
android.api = 34
android.minapi = 21
android.ndk = 25b
# 自动接受 Android SDK 许可，避免云端构建卡在交互式确认
android.accept_sdk_license = True

# 权限：读取相册图片作为主页背景
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES

# 是否请求全屏
fullscreen = 0

# 日志级别
log_level = 2

[buildozer]
log_level = 2
warn_on_root = 1
