# Crypto Friends

رسانهٔ فارسی‌زبان اخبار ارزهای دیجیتال، بلاکچین، هوش مصنوعی و فناوری‌های نو.
نسخهٔ آزمایشی (Prototype) — سایت کاملاً ایستا (Static)، بدون هزینهٔ هاست.

## ساختار

```
build.py              سازندهٔ سایت (فقط Python 3، بدون وابستگی)
config/site.json      نام، توضیح، آدرس پایه (base_url)، لینک تلگرام
config/categories.json دسته‌بندی‌ها و رنگ هرکدام
config/ads.json       دو جایگاه تبلیغ: top (زیر هدر) و bottom (قبل از فوتر)
content/news/*.json   هر خبر یک فایل JSON
content/articles/*.json هر مقاله یک فایل JSON (همان قالب خبر)
static/               CSS، JS، لوگو و آیکون‌ها
docs/                 خروجی ساخته‌شده (همین پوشه منتشر می‌شود)
```

## افزودن خبر یا مقاله

یک فایل در `content/news/` یا `content/articles/` بسازید:

```json
{
  "slug": "english-url-slug",
  "title": "عنوان فارسی",
  "emoji": "🚀",
  "category": "crypto",
  "date": "2026-12-10",
  "featured": false,
  "body": ["پاراگراف اول", "## تیتر میانی", "پاراگراف بعدی"],
  "tags": ["کریپتو", "بیت_کوین"],
  "image": "static/uploads/photo.webp"
}
```

`image` اختیاری است؛ بدون آن، یک کاور گرافیکی با رنگ دسته ساخته می‌شود.
`featured: true` خبر را در بخش «مهم/فوری» صفحهٔ اصلی و نوار فوری نشان می‌دهد.
سپس `python3 build.py` را اجرا کنید.

## تبلیغات

در `config/ads.json` برای هر جایگاه `image` (و اختیاری `mobile_image`) و `link` را پر کنید.
ابعاد پیش‌فرض: بالا 728×90، پایین 970×90، موبایل 320×100. بدون تصویر، جای خالی نشان داده می‌شود.

## انتشار

- **GitHub Pages:** Settings → Pages → Source: Deploy from a branch → `main` / `/docs`.
- **Cloudflare Pages (رایگان):** اتصال همین مخزن، Build command: `python3 build.py`، Output directory: `docs`.
  پس از اتصال دامنه، `base_url` را در `config/site.json` عوض کنید و دوباره بسازید.

## آمادهٔ توسعه

- CMS و AI Agent: فقط کافی است فایل JSON در `content/` بنویسند و `build.py` اجرا شود (مثلاً با GitHub Actions).
- مدیریت تبلیغات: همه از `config/ads.json` خوانده می‌شود.
- برچسب‌گذاری هوشمند: فیلد `tags` و `category` در هر فایل.
- تلگرام: `telegram_url` در `config/site.json` و خوراک `feed.xml` برای ربات انتشار خودکار.
