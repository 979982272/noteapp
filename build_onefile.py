# -*- coding: utf-8 -*-
import os
import sys
import PyQt5

# 获取 PyQt5 路径
qt_path = os.path.dirname(PyQt5.__file__)
plugins_path = os.path.join(qt_path, 'Qt5', 'plugins')
platforms_path = os.path.join(plugins_path, 'platforms')

# 设置环境变量
os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = plugins_path

# 构建 PyInstaller 命令
from PyInstaller.__main__ import run

args = [
    'note_app.py',
    '--onefile',
    '--windowed',
    '--name=note_app_single',
    '--clean',
    '--add-data', f'{plugins_path};PyQt5/Qt5/plugins',
    '--add-data', f'{platforms_path};PyQt5/Qt5/plugins/platforms',
    '--hidden-import', 'PyQt5.sip',
    '--hidden-import', 'PyQt5.QtCore',
    '--hidden-import', 'PyQt5.QtGui',
    '--hidden-import', 'PyQt5.QtWidgets',
]

print(f"打包参数: {args}")
run(args)
