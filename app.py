import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
import subprocess
import threading
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.ticker import MaxNLocator
import warnings
from tkinter import filedialog
import pandas as pd

warnings.filterwarnings("ignore")

# 全局配置Matplotlib中文显示
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#f5f5f5'
plt.rcParams['axes.facecolor'] = '#f5f5f5'

class EcDataApp:
    def __init__(self, root, username="访客", role="consumer", logout_callback=None):
        self.root = root
        self.username = username
        self.role = role
        self.logout_callback = logout_callback
        role_display_map = {
            "admin": "管理员",
            "merchant": "商家",
            "consumer": "消费者"
        }
        # 获取中文身份，如果找不到默认显示"未知身份"
        display_role = role_display_map.get(self.role, "未知身份")

        self.root.title(f"电商数据动态分析系统 - 当前用户: {self.username}[{display_role}]")
        self.root.geometry("1920x900")
        self.root.configure(bg="#f5f5f5")

        # 排序状态变量
        self.sort_field = "id"
        self.sort_order = "DESC"
        self.sort_text = {"id": "编号", "price": "价格"}

        # 图表缓存
        self.chart_data_cache = {}

        # ========== 1. 顶部标题 ==========
        self.title_label = tk.Label(
            root, text="电商平台商品数据看板",
            font=("微软雅黑", 26, "bold"),
            bg="#f5f5f5", fg="#333", pady=20
        )
        self.title_label.pack()
        self.user_btn = tk.Button(
            root, text="👤 个人中心",
            command=self.open_personal_center,
            bg="#607d8b", fg="white", font=("微软雅黑", 10)
        )
        # 可以用 place 放在右上角，或者用 pack/grid
        self.user_btn.place(x=1480, y=25)


        # ========== 2. 操作面板 (保持原始布局，仅补全缺失的按钮绑定) ==========
        control_frame = tk.LabelFrame(root, text="操作面板", font=("微软雅黑", 10), padx=20, pady=10, bg="#f5f5f5")
        control_frame.pack(pady=10, fill=tk.X, padx=20)

        # ========== 3. 爬虫引擎策略配置面板 (Admin专用) ==========
        self.config_frame = tk.LabelFrame(root, text="🛡️ 爬虫引擎策略配置", font=("微软雅黑", 10, "bold"), padx=20,
                                          pady=10, bg="#f5f5f5", fg="#e91e63")

        # 并发请求数 (CONCURRENT_REQUESTS)
        tk.Label(self.config_frame, text="并发请求数:", bg="#f5f5f5").grid(row=0, column=0, sticky="w", padx=5)
        self.concurrent_var = tk.IntVar(value=16)
        self.concurrent_spin = tk.Spinbox(self.config_frame, from_=1, to=32, increment=1,
                                          textvariable=self.concurrent_var, width=8)
        self.concurrent_spin.grid(row=0, column=1, padx=10)

        # 下载延迟 (DOWNLOAD_DELAY)
        tk.Label(self.config_frame, text="下载延迟(秒):", bg="#f5f5f5").grid(row=0, column=2, padx=5)
        self.delay_var = tk.DoubleVar(value=1.0)
        self.delay_spin = tk.Spinbox(self.config_frame, from_=0.0, to=10.0, increment=0.5, textvariable=self.delay_var,
                                     width=8)
        self.delay_spin.grid(row=0, column=3, padx=10)

        # 日志等级 (LOG_LEVEL)
        tk.Label(self.config_frame, text="终端日志等级:", bg="#f5f5f5").grid(row=0, column=4, padx=5)
        self.log_var = tk.StringVar(value="INFO")
        self.log_select = ttk.Combobox(self.config_frame, textvariable=self.log_var,
                                       values=("DEBUG", "INFO", "WARNING", "ERROR"), width=10, state="readonly")
        self.log_select.grid(row=0, column=5, padx=10)

        # 平台选择
        tk.Label(control_frame, text="选择平台:", font=("微软雅黑", 12), bg="#f5f5f5").grid(row=0, column=0, padx=5, pady=5)
        self.platform_var = tk.StringVar()
        self.platform_select = ttk.Combobox(
            control_frame, textvariable=self.platform_var,
            font=("微软雅黑", 12), width=10, state="readonly"
        )
        self.platform_select['values'] = ("当当网", "京东", "天猫 (预留)")
        self.platform_select.current(0)
        self.platform_select.bind("<<ComboboxSelected>>", self.on_platform_change)
        self.platform_select.grid(row=0, column=1, padx=10, pady=5)

        # 关键词输入
        tk.Label(control_frame, text="搜索商品:", font=("微软雅黑", 12), bg="#f5f5f5").grid(row=0, column=2, padx=5, pady=5)
        self.keyword_entry = tk.Entry(control_frame, font=("微软雅黑", 12), width=25)
        self.keyword_entry.insert(0, "焊接物理")
        self.keyword_entry.grid(row=0, column=3, padx=10, pady=5)

        # 功能按钮 (保持原始样式，仅补全command绑定)
        self.btn_start = tk.Button(control_frame, text=" 🚀 开始异步采集 ", command=self.start_crawl,
                                   bg="#4caf50", fg="white", font=("微软雅黑", 11, "bold"), padx=10)
        self.btn_start.grid(row=0, column=4, padx=10)

        self.btn_refresh = tk.Button(control_frame, text=" 🔄 刷新数据 ", command=self.load_data,
                                     bg="#2196f3", fg="white", font=("微软雅黑", 11), padx=10)
        self.btn_refresh.grid(row=0, column=5, padx=5)

        self.clear_btn = tk.Button(control_frame, text=" 🗑️ 清空数据库 ", command=self.clear_database,
                                   bg="#f44336", fg="white", font=("微软雅黑", 11), padx=10)
        self.clear_btn.grid(row=0, column=6, padx=10)

        self.btn_logout = tk.Button(control_frame, text=" 🚪 切换账号 ", command=self.logout,
                                    bg="#ff9800", fg="white", font=("微软雅黑", 11), padx=10)
        self.btn_logout.grid(row=1, column=4, padx=10)

        self.btn_export = tk.Button(control_frame,text=" 📥 导出Excel ",command=self.export_data,
                                    bg="#4caf50", fg="white", font=("微软雅黑", 11), padx=10)
        self.btn_export.grid(row=1, column=5, padx=10)


        # 图表类型切换 + 排序按钮 (补全基础布局，不新增复杂样式)
        btn_frame = tk.Frame(control_frame, bg="#f5f5f5")
        btn_frame.grid(row=0, column=8, padx=20, pady=5)

        self.chart_type_var = tk.StringVar(value="price_dist")
        tk.Radiobutton(btn_frame, text="价格分布", variable=self.chart_type_var,
                       value="price_dist", bg="#f5f5f5", font=("微软雅黑", 10),
                       command=self.refresh_chart).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(btn_frame, text="销量Top10", variable=self.chart_type_var,
                       value="sales_top", bg="#f5f5f5", font=("微软雅黑", 10),
                       command=self.refresh_chart).pack(side=tk.LEFT, padx=5)

        self.sort_id_btn = tk.Button(
            btn_frame, text=f"编号 ↓", command=lambda: self.switch_sort("id"),
            bg="#ff9800", fg="white", width=10, font=("微软雅黑", 10, "bold")
        )
        self.sort_id_btn.pack(side=tk.LEFT, padx=5)
        self.sort_price_btn = tk.Button(
            btn_frame, text=f"价格 ↑", command=lambda: self.switch_sort("price"),
            bg="#ff9800", fg="white", width=10, font=("微软雅黑", 10, "bold")
        )
        self.sort_price_btn.pack(side=tk.LEFT, padx=5)

        # ========== 3. 数据展示+图表混合布局 (保持原始结构) ==========
        main_content_frame = tk.Frame(root, bg="#f5f5f5")
        main_content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # 左侧数据表格
        table_frame = tk.Frame(main_content_frame, bg="#f5f5f5", bd=1, relief=tk.SUNKEN)
        table_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # 表格配置 (保持原始列定义)
        columns = ("id", "platform", "title", "price", "sales", "shop")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        style = ttk.Style()
        style.configure("Treeview", font=("微软雅黑", 10), rowheight=25)
        style.configure("Treeview.Heading", font=("微软雅黑", 11, "bold"))

        # 表头设置
        self.tree.heading("id", text="编号")
        self.tree.heading("platform", text="平台")
        self.tree.heading("title", text="商品名称")
        self.tree.heading("price", text="价格(元)")
        self.tree.heading("sales", text="销量/评论数")
        self.tree.heading("shop", text="店铺名称")

        # 列宽设置 (保持原始值)
        self.tree.column("id", width=60, anchor="center")
        self.tree.column("platform", width=80, anchor="center")
        self.tree.column("title", width=400)
        self.tree.column("price", width=100, anchor="center")
        self.tree.column("sales", width=120, anchor="center")
        self.tree.column("shop", width=150)

        # 滚动条
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 右侧图表区域 (保持原始布局)
        chart_frame = tk.Frame(main_content_frame, bg="#f5f5f5", bd=2, relief=tk.GROOVE)
        chart_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

        self.fig = plt.Figure(figsize=(8, 6), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.toolbar = NavigationToolbar2Tk(self.canvas, chart_frame)
        self.toolbar.update()
        self.toolbar.pack(fill=tk.X)

        # ========== 初始化 (保持原始逻辑) ==========
        self.load_data()
        self.refresh_chart()
        self.apply_permissions()

    # ========== 仅补全核心缺失方法，保持逻辑极简 ==========
    def on_platform_change(self, event):
        """切换平台 - 仅更新标题+刷新图表"""
        selected = self.platform_var.get()
        self.title_label.config(text=f"{selected}商品数据看板")
        self.refresh_chart()

    def switch_sort(self, field):
        """切换排序 - 极简逻辑"""
        if self.sort_field == field:
            self.sort_order = "ASC" if self.sort_order == "DESC" else "DESC"
        else:
            self.sort_field = field
            self.sort_order = "ASC"
        self.update_sort_btn_text()
        self.load_data()

    def update_sort_btn_text(self):
        """更新排序按钮文本 - 基础实现"""
        self.sort_id_btn.config(text=f"编号 {'↓' if (self.sort_field == 'id' and self.sort_order == 'DESC') else '↑'}")
        self.sort_price_btn.config(text=f"价格 {'↓' if (self.sort_field == 'price' and self.sort_order == 'DESC') else '↑'}")

    def load_data(self):
        """加载数据 - 仅修复SQL查询和基础显示"""
        try:
            # 清空表格
            for item in self.tree.get_children():
                self.tree.delete(item)

            # 连接数据库 (保持原始配置)
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="wty429006",
                database="ec_data_db"
            )
            cursor = conn.cursor()

            # 平台过滤 + 排序 (仅修复语法错误)
            platform = self.platform_var.get()
            if self.sort_field == "price":
                query = f"""
                    SELECT id, platform, title, price, sales, shop_name 
                    FROM goods 
                    WHERE platform = %s
                    ORDER BY CAST(price AS FLOAT) {self.sort_order}, id DESC
                """
                cursor.execute(query, (platform,))
            else:
                query = f"""
                    SELECT id, platform, title, price, sales, shop_name 
                    FROM goods 
                    WHERE platform = %s
                    ORDER BY {self.sort_field} {self.sort_order}
                """
                cursor.execute(query, (platform,))

            # 插入数据 (保持原始逻辑)
            for row in cursor.fetchall():
                self.tree.insert("", tk.END, values=row)

            cursor.close()
            conn.close()
            self.refresh_chart()  # 数据更新后刷新图表

        except Exception as e:
            messagebox.showerror("数据库错误", f"无法加载数据: {e}")

    def get_chart_data(self):
        """获取图表数据 - 增强健壮性，自动剥离￥等特殊符号"""
        platform = self.platform_var.get()
        cache_key = f"{platform}_{self.chart_type_var.get()}"

        # 测试阶段暂时注释掉缓存，保证每次点击都能重新读库
        # if cache_key in self.chart_data_cache:
        #     return self.chart_data_cache[cache_key]

        try:
            conn = mysql.connector.connect(
                host="localhost", user="root", password="wty429006", database="ec_data_db"
            )
            cursor = conn.cursor()

            if self.chart_type_var.get() == "price_dist":
                # 价格分布数据
                cursor.execute("SELECT price FROM goods WHERE platform = %s", (platform,))
                all_prices = []
                for row in cursor.fetchall():
                    if row[0]:
                        # 🔪 核心修复：把 "￥45.5" 这种带符号的字符串，洗成纯数字 "45.5"
                        num_str = ''.join([c for c in str(row[0]) if c.isdigit() or c == '.'])
                        # 过滤掉空值和等于 0 的无效价格
                        if num_str and float(num_str) > 0:
                            all_prices.append(float(num_str))
                data = all_prices



            else:

                # 销量Top10数据 (修正版：真正的降序Top10 + 智能防重名截断)

                cursor.execute("SELECT title, sales FROM goods WHERE platform = %s", (platform,))

                rows = cursor.fetchall()

                parsed_data = []

                for title, sales in rows:

                    try:

                        # 1. 提取销量中的纯数字

                        num = ''.join([c for c in str(sales) if c.isdigit()])

                        val = int(num) if num else 0

                        parsed_data.append((title, val))

                    except:

                        pass

                # 2. 内存真实排序：按销量数值从大到小

                parsed_data.sort(key=lambda x: x[1], reverse=True)

                # 3. 截取前10名，并反转（让第一名显示在图表最上方）

                top10_data = parsed_data[:10]

                top10_data.reverse()

                titles, sales_nums = [], []

                for item in top10_data:

                    raw_title = item[0]

                    # 🔪 核心修复：智能截断标题

                    # 如果超过 15 个字，保留前10个字和最后4个字（编号），防止名字完全一样导致柱子重叠

                    if len(raw_title) > 15:

                        short_title = raw_title[:10] + "..." + raw_title[-4:]

                    else:

                        short_title = raw_title

                    titles.append(short_title)

                    sales_nums.append(item[1])

                data = (titles, sales_nums)

            cursor.close()
            conn.close()
            self.chart_data_cache[cache_key] = data
            return data

        except Exception as e:
            # 关键：子线程里不用 messagebox，改用 print 输出到控制台，防止 GUI 假死
            print(f"后台绘图数据获取失败: {e}")
            return None

    def refresh_chart(self):
        """刷新图表 - 仅保证基础渲染，不新增复杂样式"""
        threading.Thread(target=self._render_chart, daemon=True).start()

    def _render_chart(self):
        """渲染图表 - 极简实现，仅核心功能"""
        # 1. 明确获取数据并赋值给 data 变量
        data = self.get_chart_data()

        # 2. 如果数据库报错导致没拿到数据，直接结束
        if data is None:
            return

        # 3. 开始清空画布并准备画图
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        platform = self.platform_var.get()

        if self.chart_type_var.get() == "price_dist":
            # 价格分布 - 基础直方图
            all_prices = data  # 这里就不会再报 data 未定义了！

            # 如果清洗完数据后发现列表是空的，显示暂无数据
            if not all_prices:
                ax.text(0.5, 0.5, "暂无价格数据", ha="center", va="center", fontsize=16, transform=ax.transAxes)
                ax.set_title(f"{platform} - 价格区间分布")
                self.canvas.draw()
                return

            # 如果有数据，绘制基础直方图
            bins = np.arange(0, np.percentile(all_prices, 95) + 30, 30)
            ax.hist(all_prices, bins=bins, color='#3498db', edgecolor='white', alpha=0.8)
            ax.set_title(f"{platform} - 价格区间分布")
            ax.set_xlabel('价格区间 (元)')
            ax.set_ylabel('商品数量 (件)')

        else:
            # 销量Top10 - 基础条形图
            titles, sales_nums = data
            if not titles or sum(sales_nums) == 0:
                ax.text(0.5, 0.5, "暂无销量数据", ha="center", va="center", fontsize=16, transform=ax.transAxes)
                ax.set_title(f"{platform} - 销量Top10商品")
                self.canvas.draw()
                return

            ax.barh(titles, sales_nums, color='#2ecc71', edgecolor='white')
            ax.set_title(f"{platform} - 销量Top10商品")
            ax.set_xlabel('销量/评论数')
            ax.set_ylabel('商品名称')

        self.fig.tight_layout()
        self.root.after(0, self.canvas.draw)

    def export_data(self):
        """导出功能实现"""
        # 1. 检查数据库是否有数据
        try:
            conn = mysql.connector.connect(
                host="localhost", user="root", password="wty429006", database="ec_data_db"
            )
            # 直接用 pandas 读取 SQL，非常简洁
            query = f"SELECT * FROM goods ORDER BY {self.sort_field} {self.sort_order}"
            df = pd.read_sql(query, conn)
            conn.close()

            if df.empty:
                messagebox.showwarning("提醒", "当前数据库没有可导出的数据！", parent=self.root)
                return

            # 2. 弹出保存路径选择
            file_path = filedialog.asksaveasfilename(
                parent=self.root,
                title="选择保存位置",
                defaultextension=".xlsx",
                filetypes=[("Excel表格", "*.xlsx"), ("CSV文件", "*.csv")],
                initialfile=f"电商数据导出_{self.username}"
            )

            if not file_path:
                return

            # 3. 执行保存
            if file_path.endswith('.xlsx'):
                df.to_excel(file_path, index=False, engine='openpyxl')
            else:
                df.to_csv(file_path, index=False, encoding='utf-8-sig')

            messagebox.showinfo("导出成功", f"数据已成功保存至：\n{file_path}", parent=self.root)

        except Exception as e:
            messagebox.showerror("导出错误", f"导出过程中发生异常：{e}", parent=self.root)

    def start_crawl(self):
        """启动采集 - 保持原始逻辑"""
        self.start_spider_thread()

    def start_spider_thread(self):
        """爬虫线程 - 仅修复路径和命令"""
        kw = self.keyword_entry.get().strip()
        if not kw:
            messagebox.showwarning("警告", "请输入搜索关键词！")
            return

        plat = self.platform_var.get()
        spider_map = {"当当网": "dd",
                      "京东": "jd",
                      "天猫 (预留)": "tmall"}
        spider_name = spider_map.get(plat)

        if spider_name == "tmall":
            messagebox.showinfo("提示", "天猫模块尚未实装，请尝试当当或京东！")
            return

        messagebox.showinfo("通知", f"正在尝试通过爬虫获取【{plat}】数据，请关注弹出的控制台窗口。")
        threading.Thread(target=self.run_spider_cmd, args=(spider_name, kw), daemon=True).start()

    def run_spider_cmd(self, s_name, kw):
        """执行爬虫命令 - 注入动态配置"""
        try:
            # 1. 动态获取界面上设置的：并发数、延迟、日志等级
            # 加上 hasattr 保护，防止普通用户没有面板时报错
            concurrent = self.concurrent_var.get() if hasattr(self, 'concurrent_var') else 16
            delay = self.delay_var.get() if hasattr(self, 'delay_var') else 1.0
            log_level = self.log_var.get() if hasattr(self, 'log_var') else "INFO"

            base_path = os.path.dirname(os.path.abspath(__file__))
            target_dir = os.path.join(base_path, 'crawler')

            # 2. 构造命令，使用 -s 参数覆盖 Scrapy 的默认设置
            cmd = (f'start cmd /k "scrapy crawl {s_name} '
                   f'-a keyword={kw} '
                   f'-s CONCURRENT_REQUESTS={concurrent} '
                   f'-s DOWNLOAD_DELAY={delay} '
                   f'-s LOG_LEVEL={log_level}"')

            # 3. 异步启动
            subprocess.run(cmd, shell=True, cwd=target_dir)
            self.root.after(5000, self.load_data)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", f"启动失败: {e}"))

    def clear_database(self):
        """清空数据库 - 保持原始逻辑"""
        if messagebox.askyesno("确认", "确定要清空所有已采集的数据吗？"):
            try:
                conn = mysql.connector.connect(host="localhost", user="root", password="wty429006",
                                               database="ec_data_db")
                cursor = conn.cursor()
                cursor.execute("TRUNCATE TABLE goods")
                conn.commit()
                cursor.close()
                conn.close()

                self.chart_data_cache.clear()
                self.load_data()
                messagebox.showinfo("成功", "数据库已清空！")
            except Exception as e:
                messagebox.showerror("错误", f"清空失败: {e}")

    def logout(self):
        """退出登录逻辑"""
        # 【核心修改点】：添加 parent=self.root
        # 这样弹窗就属于主界面，不会惊动后台隐藏的登录界面
        if messagebox.askyesno("退出确认", "确定要注销并返回登录界面吗？", parent=self.root):

            # 记录回调，先销毁窗口
            callback = self.logout_callback

            # 彻底销毁当前主界面窗口
            self.root.destroy()

            # 窗口销毁后再唤醒登录框，保证视觉上的“无缝衔接”
            if callback:
                callback()

    def apply_permissions(self):
        """核心逻辑：二级架构下的动态 UI 渲染 (严格对齐论文5.9章节)"""

        # 逻辑层 A：应用用户层 (User)
        if self.role in ["consumer", "merchant"]:
            # 通用限制：所有普通用户层级均物理屏蔽底层爬虫引擎配置面板
            if hasattr(self, 'config_frame'):
                self.config_frame.pack_forget()

            # 用户层内部细分逻辑：
            if self.role == "consumer":
                # 消费者子角色：禁用采集触发与全局数据库物理清空
                self.btn_start.config(state=tk.DISABLED)
                self.clear_btn.config(state=tk.DISABLED)
                self.title_label.config(text=f"电商数据看板 (用户: {self.username}-消费者)")

            elif self.role == "merchant":
                # 商家子角色：允许采集操作，但禁用全局数据库物理删除
                self.clear_btn.config(state=tk.DISABLED)
                # 确保商家能点开始采集（恢复按钮状态）
                self.btn_start.config(state=tk.NORMAL)
                self.title_label.config(text=f"商家工作台 (用户: {self.username})")

        # 逻辑层 B：系统管理层 (Admin)
        elif self.role == "admin":
            # 激活全功能权限：挂载引擎配置面板，放开所有操作限制
            self.title_label.config(text=f"系统管理后台 (管理员: {self.username})")

            self.btn_start.config(state=tk.NORMAL)
            self.clear_btn.config(state=tk.NORMAL)

            if hasattr(self, 'config_frame'):
                # 精确控制面板挂载位置，确保管理员视图的专业性
                self.config_frame.pack(pady=5, fill=tk.X, padx=20, before=self.tree.master.master)

    def open_personal_center(self):
        from personal_center import PersonalCenterWindow  # 稍后创建这个文件
        PersonalCenterWindow(self.root, self.username)

# ========== 程序入口 (补充原始缺失的启动逻辑) ==========
if __name__ == "__main__":
    root = tk.Tk()
    app = EcDataApp(root, username="测试用户", role="admin")
    root.mainloop()
