import scrapy
from urllib.parse import quote


class DdSpider(scrapy.Spider):
    name = 'dd'

    # 核心增强：模拟真实浏览器的完全体 Headers
    custom_settings = {
        'ROBOTSTXT_OBEY': False,
        'CONCURRENT_REQUESTS': 1,
        'DOWNLOAD_DELAY': 2,
        'COOKIES_ENABLED': False,  # 彻底禁用 Cookie，防止被追踪
        'DEFAULT_REQUEST_HEADERS': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Upgrade-Insecure-Requests': '1'
        }
    }

    def __init__(self, keyword=None, *args, **kwargs):
        super(DdSpider, self).__init__(*args, **kwargs)
        self.keyword = keyword if keyword else "笔记本"

    def start_requests(self):
        import time
        encoded_key = quote(self.keyword)
        # 核心：在 URL 后面强行塞一个随机时间戳，打破当当网针对该关键词的拦截缓存
        url = f"https://search.dangdang.com/?key={encoded_key}&act=input&t={int(time.time())}"

        print(f"📡 正在尝试新路径: {url}")
        yield scrapy.Request(url=url, callback=self.parse, dont_filter=True)

    def parse(self, response):
        print(f"\n🔗 响应URL: {response.url}")

        # 针对当当网多种页面布局的万能提取器
        goods_list = response.xpath('//ul[@id="component_59"]/li | //ul[contains(@class,"shoplist")]/li')
        print(f"📡 探测结果：本页发现商品数量 -> {len(goods_list)}")

        if len(goods_list) == 0:
            print("⚠️ 警告：未抓取到内容，可能是触发了验证码或重定向到了空页面。")

        for li in goods_list:
            item = {}
            # 兼容性提取标题
            title = li.xpath('.//a[@name="itemlist-title"]/@title').get()
            if not title:
                title = li.xpath('.//p[@class="name"]/a/@title').get()
            if not title:
                title = li.xpath('.//a[@class="pic"]/@title').get()

            # 提取价格
            price = li.xpath('.//p[@class="price"]/span[@class="search_now_price"]/text()').get()
            if price:
                price = price.replace('¥', '').strip()

            # 提取评论数
            sales = li.xpath('.//p[@class="star"]/a/text()').get()
            sales = sales.replace('条评论', '').strip() if sales else "0"

            # 提取店铺
            shop = li.xpath('.//p[@class="link"]/a/text()').get()

            item['platform'] = "当当网"
            item['title'] = title.strip() if title else "未知"
            item['price'] = price if price else "0.00"
            item['sales'] = sales
            item['shop_name'] = shop.strip() if shop else "当当自营"

            if item['title'] != "未知":
                yield item

        print(f"🎉 处理完成：关键词【{self.keyword}】的数据已提交给后台。")