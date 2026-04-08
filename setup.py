from cx_Freeze import setup, Executable
import os
import PyQt5

# 获取PyQt5的安装路径
pyqt5_path = os.path.dirname(PyQt5.__file__)
qt_plugins_path = os.path.join(pyqt5_path, "Qt5", "plugins")

# 确保平台插件目录存在
platforms_path = os.path.join(qt_plugins_path, "platforms")

setup(
    name="NoteApp",
    version="1.0",
    description="A simple note-taking app that appears when mouse is in bottom-right corner",
    executables=[Executable("note_app.py", base="Win32GUI")],
    options={
        "build_exe": {
            "build_exe": "dist",  # 使用dist目录作为输出目录
            "include_files": [
                (qt_plugins_path, "plugins"),
                (platforms_path, "platforms")  # 单独包含平台插件目录
            ],
            "include_msvcr": True  # 包含Microsoft Visual C++运行时
        }
    }
)