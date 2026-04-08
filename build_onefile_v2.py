# -*- coding: utf-8 -*-
import os
import sys

# 使用没有中文路径的 PyQt5
sys.path.insert(0, r'C:\PyLibs')
os.environ['PYTHONPATH'] = r'C:\PyLibs'

import PyQt5
qt_path = os.path.dirname(PyQt5.__file__)
print(f"PyQt5 path: {qt_path}")

# 构建 PyInstaller 命令
from PyInstaller.__main__ import run

args = [
    'note_app.py',
    '--onefile',
    '--windowed',
    '--name=note_app_single',
    '--clean',
    '--paths', r'C:\PyLibs',
    '--hidden-import', 'PyQt5.sip',
    '--hidden-import', 'PyQt5.QtCore',
    '--hidden-import', 'PyQt5.QtGui',
    '--hidden-import', 'PyQt5.QtWidgets',
]

print(f"打包参数: {args}")
run(args)
