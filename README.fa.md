<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-search/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-search/main/assets/logo-light.webp" width="540" alt="Papilio Search">
  </picture>
  <h1>Papilio Search</h1>
  <p>جست‌وجوی تایپ‌دار و async برای برنامه‌های ماژولار پایتون، بر پایهٔ Elasticsearch و Typesense</p>
  <p>بر پایهٔ <a href="https://www.elastic.co/elasticsearch">Elasticsearch</a> و <a href="https://typesense.org/">Typesense</a> با تزریق اختیاری <a href="https://dishka.readthedocs.io/">Dishka</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-search/blob/main/CHANGELOG.md"><img alt="نسخهٔ مخزن 0.1.2" src="https://img.shields.io/badge/version-0.1.2-3455C3"></a>
    <a href="https://pypi.org/project/papilio-search/"><img alt="نسخهٔ منتشرشده در PyPI" src="https://img.shields.io/pypi/v/papilio-search?color=3455C3"></a>
    <a href="https://github.com/amupouya/papilio-search/actions/workflows/ci.yml"><img alt="وضعیت CI روی main" src="https://github.com/amupouya/papilio-search/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="کانال تلگرام Papilio" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-search/"><img alt="پایتون 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-search/blob/main/LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-search/blob/main/docs/README.md">مستندات</a> ·
    <a href="https://github.com/amupouya/papilio-search/releases">انتشارها</a> ·
    <a href="https://github.com/amupouya/papilio-search/blob/main/CHANGELOG.md">تغییرات</a> ·
    <a href="https://github.com/amupouya/papilio-search/blob/main/README.md">English</a>
  </p>
</div>

مدل‌ها و ریپوهای تایپ‌دار را در ماژول‌های خودشان تعریف کنید. Engine را هنگام
راه‌اندازی برنامه باز کنید و برای عملیات اختصاصی هر موتور از کلاینت بومی آن استفاده کنید.

## چه چیزی می‌توانید بسازید؟

| موتور | کاربرد |
| --- | --- |
| [**Elasticsearch**](https://github.com/amupouya/papilio-search/blob/main/docs/elasticsearch.md) | جست‌وجوی متن و بردار را با فیلتر و aggregation ترکیب کنید. سندها را گروهی ثبت کنید، نتایج را با PIT پیمایش کنید و mapping را با alias تغییر دهید. |
| [**Typesense**](https://github.com/amupouya/papilio-search/blob/main/docs/typesense.md) | جست‌وجوی محصول با تکمیل خودکار، فیلتر و facet بسازید. schema را تایپ‌دار تعریف کنید و نتیجهٔ ثبت هر سند را جدا دریافت کنید. |
| **Dishka** | Engine هر موتور را در scope برنامه تزریق و repositoryهای تایپ‌دار را در provider ثبت کنید. [Elasticsearch](https://github.com/amupouya/papilio-search/blob/main/docs/elasticsearch.md#dishka) · [Typesense](https://github.com/amupouya/papilio-search/blob/main/docs/typesense.md#dishka) |

## اولین جست‌وجو با Elasticsearch

افزونهٔ Elasticsearch را از PyPI در محیط پایتون ۳.۱۱ تا ۳.۱۴ نصب کنید.

```bash
python -m pip install 'papilio-search[elasticsearch]'
```

برای یک آزمایش محلی، Elasticsearch 9.5.7 را اجرا کنید و منتظر بمانید تا
health endpoint جواب بدهد. برای اتصال به سرور دیگری، `PAPILIO_ELASTICSEARCH_URL`
را تنظیم کنید.

```bash
docker run --rm -d --name papilio-search-es -p 127.0.0.1:9200:9200 \
  -e discovery.type=single-node -e xpack.security.enabled=false \
  -e xpack.ml.enabled=false -e node.store.allow_mmap=false \
  -e 'ES_JAVA_OPTS=-Xms512m -Xmx512m' \
  docker.elastic.co/elasticsearch/elasticsearch:9.5.7
```

نمونه را با نام `es_catalog.py` ذخیره کنید. نمونه یک ایندکس می‌سازد، یک محصول
ثبت می‌کند و عنوان فارسی آن را با فیلتر قیمت جست‌وجو می‌کند.

```python
from asyncio import run
from os import getenv
from uuid import uuid4

from papilio_search import elasticsearch as es


class Product(es.Document):
    title: es.M[str] = es.mapped_field(es.field.Text(analyzer="persian"))
    price: es.M[int] = es.mapped_field(es.field.Long())

    class Index:
        name = f"papilio-demo-es-{uuid4().hex}"
        settings = {"number_of_replicas": 0}


class Products(es.Repo[Product]):
    pass


async def main() -> None:
    url = getenv("PAPILIO_ELASTICSEARCH_URL", "http://127.0.0.1:9200")
    async with es.Engine(url) as engine:
        await es.indices.create_missing(engine, Product)
        products = Products(engine)
        try:
            await products.create(
                "p1", Product(title="کیبورد مکانیکی", price=100), refresh=True
            )
            page = await products.search(
                es.match(Product.title, "كيبورد"),
                filters=[es.range_(Product.price, lte=150)],
            )
            for hit in page.hits:
                print(hit.document.title, hit.document.price)
        finally:
            await engine.native.indices.delete(index=Product.index_name())


if __name__ == "__main__":
    run(main())
```

```console
$ python es_catalog.py
کیبورد مکانیکی 100
```

[کوئری‌های ترکیبی، نوشتن گروهی و مهاجرت mapping](https://github.com/amupouya/papilio-search/blob/main/docs/elasticsearch.md)

## اولین کاتالوگ با Typesense

افزونهٔ Typesense را از PyPI نصب کنید.

```bash
python -m pip install 'papilio-search[typesense]'
```

یک سرور آزمایشی Typesense 30.2 بالا بیاورید. برای استفاده از سرور موجود
`PAPILIO_TYPESENSE_URL` و `PAPILIO_TYPESENSE_API_KEY` را تنظیم کنید.
مقادیر پیش‌فرض برای نمونهٔ محلی‌اند.

```bash
docker run --rm -d --name papilio-search-typesense -p 127.0.0.1:8108:8108 \
  --tmpfs /data typesense/typesense:30.2 --data-dir /data --api-key papilio-demo-key
```

نمونه را با نام `typesense_catalog.py` ذخیره کنید. نمونه دو محصول را ثبت،
نتیجهٔ ثبت هر سند را بررسی و پیشوند فارسی را با facet برند جست‌وجو می‌کند.

```python
from asyncio import run
from os import getenv
from uuid import uuid4

from papilio_search import typesense as ts


class Product(ts.Document, closed=True):
    title: str
    brand: ts.FacetText
    price: int


class Products(ts.Repo[Product]):
    collection = f"papilio-demo-ts-{uuid4().hex}"


async def main() -> None:
    url = getenv("PAPILIO_TYPESENSE_URL", "http://127.0.0.1:8108")
    key = getenv("PAPILIO_TYPESENSE_API_KEY", "papilio-demo-key")
    async with ts.Engine(url, api_key=key) as engine:
        await ts.collections.create_missing(engine, Products, locale="fa")
        products = Products(engine)
        try:
            async for item in products.import_many(
                [
                    Product(id="p1", title="کیبورد مکانیکی", brand="آلفا", price=100),
                    Product(id="p2", title="ماوس بی‌سیم", brand="بتا", price=80),
                ]
            ):
                if not item.success:
                    raise RuntimeError(item.error)
            result = await products.search(
                q="کیبو", query_by="title", filter_by="price:<=150", facet_by="brand"
            )
            for hit in result.get("hits", []):
                print(hit["document"]["title"], hit["document"]["price"])
        finally:
            await products.native.delete()


if __name__ == "__main__":
    run(main())
```

```console
$ python typesense_catalog.py
کیبورد مکانیکی 100
```

[تعریف collection، ثبت گروهی و جابه‌جایی alias](https://github.com/amupouya/papilio-search/blob/main/docs/typesense.md)

کانتینرهای نمونه‌ای را که بالا آوردید، بعد از آزمایش ببندید.

```bash
docker stop papilio-search-es
docker stop papilio-search-typesense
```

## خانوادهٔ Papilio

| پروژه | کاربرد |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api/blob/main/README.fa.md) | ساخت HTTP API با FastAPI و Litestar. |
| [Papilio DB](https://github.com/amupouya/papilio-db/blob/main/README.fa.md) | دیتابیس رابطه‌ای، ریپوهای تایپ‌دار و مهاجرت schema. |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks/blob/main/README.fa.md) | کارهای پس‌زمینه، زمان‌بندی و رویدادها. |
| [Papilio Tools](https://github.com/amupouya/papilio-tools/blob/main/README.fa.md) | کشف خودکار، خواندن و نوشتن فایل‌های تایپ‌دار، تنظیمات، کش و ابزارهای زبان. |

[اعلام نسخه‌ها در تلگرام](https://t.me/papilio_framework)

## مجوز

Papilio Search تحت [مجوز MIT](https://github.com/amupouya/papilio-search/blob/main/LICENSE) منتشر می‌شود.

[راهنمای مشارکت](https://github.com/amupouya/papilio-search/blob/main/CONTRIBUTING.md)
