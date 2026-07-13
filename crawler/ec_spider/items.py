import scrapy

class EcSpiderItem(scrapy.Item):
    # 对应你数据库中的字段
    platform = scrapy.Field()    # 平台（京东/淘宝）
    title = scrapy.Field()       # 商品标题
    price = scrapy.Field()       # 价格
    sales = scrapy.Field()       # 销量
    shop_name = scrapy.Field()   # 店铺名