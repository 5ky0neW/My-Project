import tkinter as tk
from login import LoginWindow  # 导入登录窗口

if __name__ == "__main__":
    login_root = tk.Tk()
    LoginWindow(login_root)
    login_root.mainloop()