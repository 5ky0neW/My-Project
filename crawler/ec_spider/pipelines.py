import mysql.connector

class EcSpiderPipeline:
    def open_spider(self, spider):
        self.conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='wty429006',
            database='ec_data_db'
        )
        self.cursor = self.conn.cursor()

    def process_item(self, item, spider):
        try:
            # 数据清洗：过滤空值、截断超长内容、转义特殊字符
            title = item['title'][:200] if item.get('title') else '未知'  # 标题截断防超长
            price = item['price'] if item.get('price') else '0.00'
            # 销量字段统一格式，保留数字+文字，最长50字符
            sales = item['sales'][:50] if item.get('sales') else '0条评价'
            shop_name = item['shop_name'][:100] if item.get('shop_name') else '未知店铺'
            platform = item['platform'][:20] if item.get('platform') else '未知平台'

            # 先查是否存在
            check_sql = "SELECT id FROM goods WHERE title = %s"
            self.cursor.execute(check_sql, (title,))
            result = self.cursor.fetchone()

            if result:
                update_sql = """
                    UPDATE goods 
                    SET price = %s, sales = %s, platform = %s, shop_name = %s 
                    WHERE title = %s
                """
                self.cursor.execute(update_sql, (price, sales, platform, shop_name, title))
            else:
                insert_sql = "INSERT INTO goods (platform, title, price, sales, shop_name) VALUES (%s, %s, %s, %s, %s)"
                self.cursor.execute(insert_sql, (platform, title, price, sales, shop_name))

            self.conn.commit()
        except Exception as e:
            print(f"同步失败: {e} | 失败数据: {item}")
            self.conn.rollback()  # 失败时回滚，避免事务异常
        return item

    def close_spider(self, spider):
        self.cursor.close()
        self.conn.close()