import sys
import os
import json
import winreg
from PyQt5.QtWidgets import QApplication, QWidget, QTextEdit, QVBoxLayout, QPushButton, QHBoxLayout, QGraphicsDropShadowEffect, QCheckBox
from PyQt5.QtCore import Qt, QPoint, QTimer, QEvent
from PyQt5.QtGui import QCursor, QColor
import ctypes
from ctypes import wintypes

class IndicatorBar(QWidget):
    """隐藏时的指示条"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Tool | Qt.FramelessWindowHint)
        self.setFixedSize(8, 60)  # 细长的指示条
        self.setStyleSheet("""
            QWidget {
                background-color: #4CAF50;
                border-top-left-radius: 4px;
                border-bottom-left-radius: 4px;
            }
        """)
        
    def show_at_right_edge(self):
        """显示在屏幕右边缘"""
        screen = QApplication.desktop().screenGeometry()
        self.move(screen.width() - self.width(), screen.height() - self.height() - 100)
        self.show()

class CheckBoxWithCheck(QCheckBox):
    """带打钩效果的复选框"""
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        
    def paintEvent(self, event):
        super().paintEvent(event)
        if self.isChecked():
            from PyQt5.QtGui import QPainter, QPen
            from PyQt5.QtCore import Qt as QtCore
            from PyQt5.QtWidgets import QStyleOptionButton, QStyle
            
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            
            # 获取指示器位置
            opt = QStyleOptionButton()
            opt.initFrom(self)
            opt.text = self.text()
            opt.icon = self.icon()
            
            indicator_rect = self.style().subElementRect(
                QStyle.SE_CheckBoxIndicator, 
                opt, 
                self
            )
            
            # 绘制白色打钩
            painter.setPen(QPen(QtCore.white, 2))
            x = indicator_rect.center().x()
            y = indicator_rect.center().y()
            
            # 绘制对勾
            painter.drawLine(x - 3, y, x - 1, y + 3)
            painter.drawLine(x - 1, y + 3, x + 4, y - 3)
            painter.end()

class NoteApp(QWidget):
    def __init__(self):
        super().__init__()
        
        # 数据文件路径 - 使用exe所在目录
        if getattr(sys, 'frozen', False):
            # 打包后的exe运行
            app_dir = os.path.dirname(sys.executable)
        else:
            # 开发环境运行
            app_dir = os.path.dirname(os.path.abspath(__file__))
        self.data_file = os.path.join(app_dir, 'note_data.json')
        
        # 创建指示条
        self.indicator = IndicatorBar()
        
        self.initUI()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_mouse_position)
        self.timer.start(100)  # 每100毫秒检查一次鼠标位置
        self.is_visible = False
        # 移除系统标题栏，使用无边框设计
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setGeometry(0, 0, 612, 620)  # 设置初始大小为612*620像素
        # 允许窗口调整大小
        self.setMinimumSize(200, 200)
        self.setMaximumSize(1000, 1000)
        self.hide()
        
        # 启动时显示指示条
        self.indicator.show_at_right_edge()
        
        # 延迟执行Windows API移除黑色边框
        QTimer.singleShot(100, self.remove_window_border)
        
        # 使用定时器检查鼠标点击（替代全局钩子）
        self.click_timer = QTimer(self)
        self.click_timer.timeout.connect(self.check_click_outside)
        self.click_timer.start(50)  # 每50ms检查一次
        self.last_mouse_pos = None
        self.mouse_pressed = False
        
        # 加载保存的数据
        self.load_data()
        
        # 加载开机启动设置
        self.load_startup_setting()
        
        # 注释掉自动保存定时器，改为隐藏时保存
        # self.save_timer = QTimer(self)
        # self.save_timer.timeout.connect(self.save_data)
        # self.save_timer.start(5000)  # 每5秒自动保存一次
    
    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        # 顶部标题栏布局
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)
        
        # 标题标签
        self.title_label = QPushButton("📝 我的便签")
        self.title_label.setEnabled(False)
        self.title_label.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #8B7355;
                border: none;
                font-size: 14px;
                font-weight: bold;
                padding: 5px;
            }
        """)
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        
        # 关闭按钮
        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: #ff6b6b;
                color: white;
                border: none;
                border-radius: 14px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ff5252;
                transform: scale(1.1);
            }
            QPushButton:pressed {
                background-color: #ff3838;
            }
        """)
        self.close_btn.clicked.connect(self.close_application)
        header_layout.addWidget(self.close_btn)
        
        layout.addLayout(header_layout)
        
        # 开机启动选项
        self.startup_checkbox = CheckBoxWithCheck(" 开机自动启动")
        self.startup_checkbox.setStyleSheet("""
            CheckBoxWithCheck {
                color: #8B7355;
                font-size: 14px;
                padding: 5px;
                spacing: 5px;
            }
            CheckBoxWithCheck::indicator {
                width: 16px;
                height: 16px;
                border: 2px solid #C4B49A;
                border-radius: 3px;
                background-color: #FFFFFF;
            }
            CheckBoxWithCheck::indicator:checked {
                background-color: #4CAF50;
                border-color: #4CAF50;
            }
        """)
        self.startup_checkbox.stateChanged.connect(self.on_startup_changed)
        layout.addWidget(self.startup_checkbox)
        
        # 文本编辑区域
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("写下你的想法...")
        self.text_edit.setStyleSheet("""
            QTextEdit {
                background-color: #FFFFFF;
                border: 1px solid #E0D5C0;
                border-radius: 10px;
                padding: 15px;
                font-size: 22px;
                color: #5C4A3A;
                line-height: 1.6;
            }
            QTextEdit:focus {
                border: 1px solid #C4B49A;
            }
        """)
        layout.addWidget(self.text_edit)
        
        # 底部状态栏
        footer_layout = QHBoxLayout()
        self.status_label = QPushButton("💡 点击外部隐藏，鼠标移至右下角显示")
        self.status_label.setEnabled(False)
        self.status_label.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #A09080;
                border: none;
                font-size: 18px;
                padding: 5px;
            }
        """)
        footer_layout.addWidget(self.status_label)
        layout.addLayout(footer_layout)
        
        self.setLayout(layout)
        
        # 主窗口样式 - 温暖柔和的配色
        self.setStyleSheet("""
            NoteApp {
                background-color: #FFF9E6;
                border: 1px solid #E8D5B7;
                border-radius: 8px;
            }
            QWidget {
                background-color: #FFF9E6;
            }
        """)
        
        # 移除阴影效果（阴影导致FramelessWindowHint窗口出现黑色边框）
        # 改用内边距来营造层次感
    
    def close_application(self):
        # 保存数据后关闭整个应用程序
        self.save_data()
        QApplication.instance().quit()
    
    def get_executable_path(self):
        """获取可执行文件的完整路径"""
        if getattr(sys, 'frozen', False):
            # 打包后的exe运行
            return sys.executable
        else:
            # 开发环境运行
            return os.path.abspath(sys.argv[0])
    
    def is_startup_enabled(self):
        """检查是否已设置为开机启动"""
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                r"Software\Microsoft\Windows\CurrentVersion\Run", 
                0, winreg.KEY_READ)
            try:
                value, _ = winreg.QueryValueEx(key, "NoteApp")
                winreg.CloseKey(key)
                return value == self.get_executable_path()
            except WindowsError:
                winreg.CloseKey(key)
                return False
        except WindowsError:
            return False
    
    def set_startup(self, enabled):
        """设置或取消开机启动"""
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                r"Software\Microsoft\Windows\CurrentVersion\Run", 
                0, winreg.KEY_WRITE)
            if enabled:
                winreg.SetValueEx(key, "NoteApp", 0, winreg.REG_SZ, 
                    self.get_executable_path())
            else:
                try:
                    winreg.DeleteValue(key, "NoteApp")
                except WindowsError:
                    pass
            winreg.CloseKey(key)
            return True
        except WindowsError as e:
            print(f"设置开机启动失败: {e}")
            return False
    
    def load_startup_setting(self):
        """加载开机启动设置到UI"""
        is_enabled = self.is_startup_enabled()
        self.startup_checkbox.setChecked(is_enabled)
    
    def on_startup_changed(self, state):
        """开机启动选项改变时的处理"""
        enabled = (state == Qt.Checked)
        if self.set_startup(enabled):
            status = "已开启" if enabled else "已关闭"
            print(f"开机启动{status}")
        else:
            # 设置失败，恢复原状态
            self.startup_checkbox.setChecked(not enabled)
    
    def load_data(self):
        # 从JSON文件加载数据
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.text_edit.setPlainText(data.get('content', ''))
        except Exception as e:
            print(f"加载数据失败: {e}")
    
    def save_data(self):
        # 保存数据到JSON文件
        try:
            data = {
                'content': self.text_edit.toPlainText()
            }
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存数据失败: {e}")
    
    def remove_window_border(self):
        """使用Windows API移除窗口边框和阴影"""
        try:
            # 获取窗口句柄 - 转换为int类型
            hwnd = int(self.winId())
            
            if hwnd == 0:
                return
            
            # 使用DWM API禁用窗口阴影
            DWMWA_NCRENDERING_POLICY = 2
            DWMNCRP_DISABLED = 2
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 
                DWMWA_NCRENDERING_POLICY, 
                ctypes.byref(ctypes.c_int(DWMNCRP_DISABLED)), 
                ctypes.sizeof(ctypes.c_int)
            )
            
            # 获取当前窗口样式
            GWL_STYLE = -16
            GWL_EXSTYLE = -20
            
            # 移除窗口边框样式
            WS_BORDER = 0x00800000
            WS_CAPTION = 0x00C00000
            WS_THICKFRAME = 0x00040000
            WS_DLGFRAME = 0x00400000
            
            # 扩展样式
            WS_EX_CLIENTEDGE = 0x00000200
            WS_EX_WINDOWEDGE = 0x00000100
            WS_EX_STATICEDGE = 0x00020000
            
            # 获取并修改样式
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_STYLE)
            style &= ~WS_BORDER
            style &= ~WS_CAPTION
            style &= ~WS_THICKFRAME
            style &= ~WS_DLGFRAME
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_STYLE, style)
            
            # 获取并修改扩展样式
            ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ex_style &= ~WS_EX_CLIENTEDGE
            ex_style &= ~WS_EX_WINDOWEDGE
            ex_style &= ~WS_EX_STATICEDGE
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)
            
            # 刷新窗口
            SWP_FRAMECHANGED = 0x0020
            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            SWP_SHOWWINDOW = 0x0040
            ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 
                SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW)
        except Exception as e:
            print(f"移除边框失败: {e}")
    
    def show_note(self):
        screen = QApplication.desktop().screenGeometry()
        # 将便签放在屏幕右下角，状态栏上方（预留60像素的高度）
        self.move(screen.width() - self.width() - 10, screen.height() - self.height() - 60)
        self.show()
        self.is_visible = True
        # 隐藏指示条
        self.indicator.hide()
        # 再次尝试移除边框
        QTimer.singleShot(50, self.remove_window_border)
    
    def hide_note(self):
        # 隐藏前先保存数据
        self.save_data()
        self.hide()
        self.is_visible = False
        # 显示指示条
        self.indicator.show_at_right_edge()
    
    def mousePressEvent(self, event):
        # 允许拖动窗口
        self.old_pos = event.globalPos()
    
    def mouseMoveEvent(self, event):
        # 实现窗口拖动
        delta = QPoint(event.globalPos() - self.old_pos)
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.old_pos = event.globalPos()
    
    def check_mouse_position(self):
        screen = QApplication.desktop().screenGeometry()
        cursor_pos = QCursor.pos()
        # 检查鼠标是否在屏幕右下角区域（22x61像素，与指示条大小一致）
        if (screen.width() - cursor_pos.x() < 22 and 
            screen.height() - cursor_pos.y() < 61):
            if not self.is_visible:
                self.show_note()
    
    def check_click_outside(self):
        # 检查鼠标点击是否在窗口外部
        if not self.is_visible:
            return
        
        # 获取当前鼠标位置
        cursor_pos = QCursor.pos()
        
        # 检查鼠标左键是否按下（使用Windows API）
        VK_LBUTTON = 0x01
        is_pressed = ctypes.windll.user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000 != 0
        
        if is_pressed and not self.mouse_pressed:
            # 鼠标刚按下
            self.mouse_pressed = True
            # 检查点击位置是否在窗口外
            if not self.geometry().contains(cursor_pos):
                self.hide_note()
        elif not is_pressed:
            # 鼠标已释放
            self.mouse_pressed = False

if __name__ == '__main__':
    app = QApplication(sys.argv)
    note_app = NoteApp()
    sys.exit(app.exec_())