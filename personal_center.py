import tkinter as tk
from tkinter import messagebox
import mysql.connector


class PersonalCenterWindow:
    def __init__(self, parent, username):
        self.window = tk.Toplevel(parent)
        self.window.title("个人中心")
        self.window.geometry("450x550")
        self.username = username

        # 数据库配置
        self.db_config = {
            "host": "localhost",
            "user": "root",
            "password": "wty429006",
            "database": "ec_data_db"
        }

        self.setup_ui()
        self.load_user_data()

    def setup_ui(self):
        tk.Label(self.window, text="个人信息管理", font=("微软雅黑", 16, "bold")).pack(pady=20)

        form_frame = tk.Frame(self.window)
        form_frame.pack(padx=30, fill=tk.X)

        # 1. 账号 (只读)
        tk.Label(form_frame, text="登录账号:").grid(row=0, column=0, sticky="w", pady=10)
        self.ent_user = tk.Entry(form_frame, state='readonly', width=30)
        self.ent_user.grid(row=0, column=1, pady=10)

        # 2. 修改密码区
        tk.Label(form_frame, text="--- 修改密码 ---", fg="gray").grid(row=1, column=0, columnspan=2, pady=15)

        tk.Label(form_frame, text="原密码:").grid(row=2, column=0, sticky="w")
        self.ent_old_pwd = tk.Entry(form_frame, show="*", width=30)
        self.ent_old_pwd.grid(row=2, column=1, pady=5)

        tk.Label(form_frame, text="新密码:").grid(row=3, column=0, sticky="w")
        self.ent_new_pwd = tk.Entry(form_frame, show="*", width=30)
        self.ent_new_pwd.grid(row=3, column=1, pady=5)
        # 实时校验：绑定键盘释放事件
        self.ent_new_pwd.bind("<KeyRelease>", self.real_time_validate)

        tk.Label(form_frame, text="确认新密码:").grid(row=4, column=0, sticky="w")
        self.ent_conf_pwd = tk.Entry(form_frame, show="*", width=30)
        self.ent_conf_pwd.grid(row=4, column=1, pady=5)

        # 3. 状态提示标签 (实时校验结果)
        self.lbl_msg = tk.Label(self.window, text="", fg="red", font=("微软雅黑", 9))
        self.lbl_msg.pack(pady=5)

        # 4. 操作按钮
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="保存修改", bg="#4caf50", fg="white", width=12,
                  command=self.save_changes).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="取消", width=10,
                  command=self.window.destroy).pack(side=tk.LEFT, padx=10)

    def load_user_data(self):
        """查：从数据库读取当前用户信息"""
        self.ent_user.config(state='normal')
        self.ent_user.insert(0, self.username)
        self.ent_user.config(state='readonly')

    def real_time_validate(self, event=None):
        """实时校验：检查密码强度"""
        pwd = self.ent_new_pwd.get()
        if len(pwd) < 6:
            self.lbl_msg.config(text="密码长度至少需要6位", fg="red")
        else:
            self.lbl_msg.config(text="密码格式通过", fg="green")

    def save_changes(self):
        """改：验证并更新密码"""
        old_p = self.ent_old_pwd.get()
        new_p = self.ent_new_pwd.get()
        conf_p = self.ent_conf_pwd.get()

        # 1. 基础合法性校验
        if not old_p or not new_p:
            messagebox.showwarning("提醒", "原密码和新密码不能为空")
            return

        if new_p != conf_p:
            messagebox.showerror("错误", "两次输入的新密码不一致")
            return

        if len(new_p) < 6:
            messagebox.showerror("错误", "新密码太短")
            return

        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()

            # 2. 验证原密码是否正确
            cursor.execute("SELECT password FROM users WHERE username=%s", (self.username,))
            db_pwd = cursor.fetchone()[0]

            if old_p != db_pwd:
                messagebox.showerror("验证失败", "原密码输入错误")
                return

            # 3. 执行更新
            cursor.execute("UPDATE users SET password=%s WHERE username=%s", (new_p, self.username))
            conn.commit()

            messagebox.showinfo("成功", "个人信息及密码已成功更新！")
            self.window.destroy()

        except Exception as e:
            messagebox.showerror("数据库错误", str(e))
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()