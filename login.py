import tkinter as tk
from tkinter import messagebox
import mysql.connector


class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("系统登录")
        self.root.geometry("400x350")  # 稍微调高一点窗口以适应提示

        # ========== 新增：安全控制变量 ==========
        self.login_attempts = 0  # 当前错误次数
        self.max_attempts = 3  # 最大允许错误次数

        tk.Label(root, text="电商数据系统登录", font=("微软雅黑", 16, "bold")).pack(pady=20)

        # 账号密码输入区
        frame = tk.Frame(root)
        frame.pack(pady=10)

        tk.Label(frame, text="账号:").grid(row=0, column=0, pady=5)
        self.ent_user = tk.Entry(frame)
        self.ent_user.grid(row=0, column=1, pady=5)

        tk.Label(frame, text="密码:").grid(row=1, column=0, pady=5)
        self.ent_pwd = tk.Entry(frame, show="*")
        self.ent_pwd.grid(row=1, column=1, pady=5)

        # 把按钮变成实例变量 (self.btn_login)，以便后面锁定它
        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=10)

        self.btn_login = tk.Button(btn_frame, text="登录", width=12, bg="#2196f3", fg="white", command=self.login_logic)
        self.btn_login.grid(row=0, column=0, padx=10)

        self.btn_register = tk.Button(btn_frame, text="注册账号", width=12, bg="#4caf50", fg="white",
                                      command=self.open_register_window)
        self.btn_register.grid(row=0, column=1, padx=10)

        # 忘记密码 (做成文字链接样式的按钮)
        self.btn_forgot = tk.Button(root, text="忘记密码？", bd=0, fg="#9e9e9e", cursor="hand2",
                                    command=self.forgot_password)
        self.btn_forgot.pack()

        # 提示标签（可选，用于显示剩余次数）
        self.lbl_status = tk.Label(root, text="", fg="red")
        self.lbl_status.pack()

    def forgot_password(self):
        messagebox.showinfo(
            "密码找回",
            "本系统已启用最高安全级别的角色访问控制(RBAC)。\n\n为保证商业数据安全，系统不提供在线密码找回功能。\n密码重置请使用企业内部微信直接联系系统管理员：\n📧 wentingyun2718@gmail.com\n📞 400-123-4567"
        )

    # ========== 新增点 2：注册账号功能 ==========
    def open_register_window(self):
        reg_win = tk.Toplevel(self.root)
        reg_win.title("用户注册")
        reg_win.geometry("400x400")  # 稍微调高高度以容纳新字段

        tk.Label(reg_win, text="新用户注册", font=("微软雅黑", 14, "bold")).pack(pady=10)

        frame = tk.Frame(reg_win)
        frame.pack(pady=10)

        # 1. 账号密码字段
        tk.Label(frame, text="账号:").grid(row=0, column=0, pady=5, sticky="e")
        ent_u = tk.Entry(frame)
        ent_u.grid(row=0, column=1, pady=5)

        tk.Label(frame, text="密码:").grid(row=1, column=0, pady=5, sticky="e")
        ent_p = tk.Entry(frame, show="*")
        ent_p.grid(row=1, column=1, pady=5)

        tk.Label(frame, text="确认密码:").grid(row=2, column=0, pady=5, sticky="e")
        ent_cp = tk.Entry(frame, show="*")
        ent_cp.grid(row=2, column=1, pady=5)

        # 2. 身份选择下拉框 (Combobox)
        tk.Label(frame, text="注册身份:").grid(row=3, column=0, pady=5, sticky="e")
        role_var = tk.StringVar(value="消费者")
        from tkinter import ttk
        role_sel = ttk.Combobox(frame, textvariable=role_var, values=("消费者", "商家"), state="readonly", width=17)
        role_sel.grid(row=3, column=1, pady=5)

        # 3. 动态邀请码区域 (初始隐藏)
        invite_label = tk.Label(frame, text="商家邀请码:")
        ent_invite = tk.Entry(frame, show="*")

        def on_role_change(event):
            """监听下拉框变化，动态显示/隐藏邀请码"""
            if role_var.get() == "商家":
                invite_label.grid(row=4, column=0, pady=5, sticky="e")
                ent_invite.grid(row=4, column=1, pady=5)
            else:
                invite_label.grid_forget()
                ent_invite.grid_forget()

        role_sel.bind("<<ComboboxSelected>>", on_role_change)

        # 4. 注册执行逻辑
        def do_register():
            u = ent_u.get().strip()
            p = ent_p.get().strip()
            cp = ent_cp.get().strip()
            role_name = role_var.get()
            invite_code = ent_invite.get().strip()

            if not u or not p:
                messagebox.showwarning("提示", "账号和密码不能为空！", parent=reg_win)
                return
            if p != cp:
                messagebox.showerror("错误", "两次输入的密码不一致！", parent=reg_win)
                return

            # 身份逻辑处理
            target_role = "consumer" # 默认注册为消费者
            if role_name == "商家":
                # 校验邀请码
                if invite_code != "666888":
                    messagebox.showerror("验证失败", "商家邀请码错误，请联系管理员获取！", parent=reg_win)
                    return
                target_role = "merchant" # 设为商家

            try:
                conn = mysql.connector.connect(host="localhost", user="root", password="wty429006",
                                               database="ec_data_db")
                cursor = conn.cursor()

                # 检查账号名
                cursor.execute("SELECT id FROM users WHERE username=%s", (u,))
                if cursor.fetchone():
                    messagebox.showerror("错误", "该账号已被注册！", parent=reg_win)
                    return

                # 写入数据库，使用动态确定的 target_role
                cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)", (u, p, target_role))
                conn.commit()

                messagebox.showinfo("注册成功", f"账号【{u}】已成功注册为【{role_name}】！", parent=reg_win)
                reg_win.destroy()
            except Exception as e:
                messagebox.showerror("数据库错误", str(e), parent=reg_win)
            finally:
                if 'conn' in locals() and conn.is_connected():
                    conn.close()

        tk.Button(reg_win, text="立即注册", bg="#ff9800", fg="white", width=15, command=do_register).pack(pady=20)
    def login_logic(self):
        # 1. 终极拦截：如果已经被锁定，直接拒绝执行后续逻辑
        if self.login_attempts >= self.max_attempts:
            messagebox.showerror("账号锁定", "错误次数超限，系统已锁定，请联系管理员！")
            return

        # 获取输入并去掉首尾空格
        u = self.ent_user.get().strip()
        p = self.ent_pwd.get().strip()

        # 2. 格式校验：非空检查
        if not u or not p:
            messagebox.showwarning("格式错误", "用户名和密码不能为空！")
            return

        # 3. 数据库验证
        try:
            conn = mysql.connector.connect(host="localhost", user="root", password="wty429006", database="ec_data_db")
            cursor = conn.cursor()
            cursor.execute("SELECT role FROM users WHERE username=%s AND password=%s", (u, p))
            res = cursor.fetchone()

            if res:
                # 验证通过：重置错误次数并跳转
                self.login_attempts = 0
                self.lbl_status.config(text="")

                role = res[0]  # 直接读出 "admin", "merchant", "consumer"

                self.root.withdraw()  # 1. 尝试隐藏
                self.root.overrideredirect(True)  # 2. 核心：去掉边框和标题栏（让它变成一个抓不住的幽灵）
                self.root.geometry("0x0+0+0")  # 3. 极速缩减：把它变成屏幕左上角一个 0 像素的点

                self.root.update()  # 强制刷新，让上面三步立即生效

                self.start_main_app(u, role)  # 现在去启动主程序，它再也没法挡路了
            else:
                # 验证失败：增加错误次数
                self.login_attempts += 1
                remaining = self.max_attempts - self.login_attempts

                # 明确提示
                if remaining > 0:
                    self.lbl_status.config(text=f"账号或密码错误，还剩 {remaining} 次机会")
                    messagebox.showerror("登录失败", f"账号或密码错误！\n请注意：您还有 {remaining} 次尝试机会。")
                else:
                    # 次数耗尽：禁用登录按钮变灰
                    self.lbl_status.config(text="连续错误3次，登录已锁定")
                    self.btn_login.config(state=tk.DISABLED, bg="gray")
                    messagebox.showerror("安全锁定", "连续输入错误 3 次，出于安全考虑，登录功能已暂时锁定。")

        except Exception as e:
            messagebox.showerror("数据库错误", str(e))

    def start_main_app(self, username, role):
        # 注意：这里去掉了 show_login_window 后面的括号！
        from app import EcDataApp
        main_root = tk.Toplevel(self.root)
        main_root.protocol("WM_DELETE_WINDOW", self.root.destroy)
        app = EcDataApp(main_root, username, role, logout_callback=self.show_login_window)

    def show_login_window(self):
        """此函数会被 app.py 远程调用，用于注销返回"""
        # 1. 清空输入框（顺便修复了之前重复清理账号的笔误）
        self.ent_user.delete(0, tk.END)
        self.ent_pwd.delete(0, tk.END)

        # 2. 【核心修复】解开隐身咒
        self.root.overrideredirect(False)  # 找回边框和标题栏
        self.root.geometry("400x350")  # 恢复正常大小
        self.root.deiconify()  # 重新显示窗口
        self.root.lift()  # 把窗口提到最前面