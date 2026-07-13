import mysql.connector

class DBConnector:
    def __init__(self):
        self.config = {
            'host': 'localhost',
            'user': 'root',       # 你的数据库用户名
            'password': 'wty429006', # 你的数据库密码
            'database': 'ec_data_db'
        }

    def get_connection(self):
        return mysql.connector.connect(**self.config)

    def fetch_all_goods(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM goods ORDER BY crawl_time DESC")
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result