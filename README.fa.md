<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.webp">
    <img src="assets/logo-light.webp" width="540" alt="Papilio Search">
  </picture>
  <h1>Papilio Search</h1>
  <p>ابزارهای تایپ‌دار جست‌وجو برای برنامه‌های ماژولار پایتون</p>
  <p>
    <a href="docs/README.md">مستندات</a> ·
    <a href="CONTRIBUTING.md">مشارکت</a> ·
    <a href="LICENSE">MIT</a> ·
    <a href="README.md">English</a>
  </p>
</div>

## نسخهٔ توسعه

نسخهٔ `0.1.0.dev1` زیرساخت بسته را برای پایتون ۳.۱۱ تا ۳.۱۴ آماده می‌کند. [مخزن‌های تایپ‌دار Elasticsearch](docs/elasticsearch.md) و تزریق اختیاری Dishka در دسترس‌اند.

از داخل checkout، بسته را در یک محیط مجازی نصب کنید.

```bash
python -m pip install .
python -I -c 'from importlib.metadata import version; import papilio_search; print(version("papilio-search"))'
```

خروجی `0.1.0.dev1` است. فرمان‌های ساخت و بررسی را در [راهنمای مشارکت](CONTRIBUTING.md) ببینید.
