# Правила для правок сайта phoneprivacylab.com

Статический сайт на чистых HTML, CSS и JS. Сборки нет: файлы в `site/` и есть сайт. Cloudflare выкладывает папку `site/` после каждого коммита в `main`.

## Структура

```
site/
├── index.html                      главная, ключ "phone verification privacy"
├── contact/index.html              /contact/
├── privacy-policy/index.html       /privacy-policy/
├── blog/<slug>/index.html          статьи /blog/<slug>/
├── 404.html
├── css/  tokens.css (цвета, шрифты), base.css, layout.css, components.css, article.css, print.css
├── js/   main.js (точка входа), theme.js, nav.js, database.js, forms.js
├── img/
├── _headers                        заголовки безопасности и noindex (Cloudflare)
├── sitemap.xml, rss.xml, robots.txt
tools/check_site.py                 проверка после правок (ошибки, длина предложений, title/description, запрещённые ключи)
tools/build_feeds.py                пересборка sitemap.xml и rss.xml по всем страницам
```

## Обязательные правила

1. **URL со слэшем на конце**: внутренние ссылки только вида `href="/contact/"`, `href="/blog/sim-swap-protection/"`. Без `.html`, без `index.html`. Главная: `href="/"`.
2. **Новая страница** = папка с `index.html`: `site/about/index.html` → `/about/`. Шапку, подвал и `<head>` копировать с существующей страницы того же типа (статья: любая из `site/blog/*/index.html`; простая страница: `site/contact/index.html`).
3. **В каждой странице**: один `<h1>`, уникальные `<title>` (до 60 символов) и `meta description` (120-155 символов), `canonical` с полным URL и слэшем на конце (`https://phoneprivacylab.com/about/`), `og:url` такой же.
4. **Инлайн-скрипт темы в `<head>` не менять.** Его SHA-256 прописан в CSP в `site/_headers`; если скрипт изменить, браузер его заблокирует. Другие инлайн-скрипты не добавлять: только файлы в `site/js/`.
5. **Сторонние скрипты, шрифты, трекеры и cookies не добавлять** (сайт о приватности, это часть позиционирования). Новый внешний сервис = добавить его домен в CSP в `site/_headers`.
6. **Новая статья или страница**: запустить `python tools/build_feeds.py` (обновит sitemap.xml и rss.xml) и добавить её в `site/search-index.json`; поставить на неё ссылки минимум из 2 существующих статей и из темы блога.

## Тон: дружеский, на «ты» с читателем (решение владельца, 2026-12-08)

Daniel говорит с читателем как знающий друг, а не как отчёт. Простыми словами, тепло, но без панибратства.

- Обращение к читателю на "you", автор говорит от первого лица "I". Сокращения обязательны: I'm, you're, it's, don't, can't, you'll.
- Простые слова вместо канцелярита: "use" вместо "utilize", "help" вместо "facilitate", "about" вместо "approximately".
- Каждый термин объясняется при первом упоминании, в той же или следующей фразе. Пример: "A SIM swap is when someone talks your carrier into moving your number to their SIM card."
- Можно обращаться к читателю напрямую и задавать вопросы: "Ever wondered why every app wants your number? Here's the short answer."
- H2 можно писать разговорно ("Why do apps want your number?"), но ключевые сущности из H2 не выбрасывать.
- Без сленга, эмодзи, хайпа и запугивания. Восклицательный знак: максимум один на страницу (например, "Hi!" в H1 главной).
- Юридические страницы тоже простым языком, но смысл должен остаться точным.
- Тон не отменяет фактов: цифры, даты, ссылки и источники сохраняются как есть, новые факты без проверки не добавляются.

## Редакционная политика (тексты на английском)

- Предложения не длиннее 20 слов, абзацы по 2-4 предложения, ответ сразу под каждым H2.
- **Никаких длинных (—) и средних (–) тире**, включая диапазоны: "10 to 20".
- Каждый факт проверяется по первоисточнику (NIST, FTC, FCC, FBI IC3, CISA, справка платформы) и ссылается на него в тексте и в блоке Sources. Не выдумывать цифры, ссылки, личный опыт автора.
- Автор: Daniel Moore, Privacy & SMS Verification Researcher, основатель Phone Privacy Lab. Он также пишет для SMSFAST.
- **Запрещены как целевые ключи** (Title, H1, URL, анкоры): "receive SMS online", "temporary phone numbers", "virtual numbers for verification". Это коммерческие запросы SMSFAST.com. SMSFAST упоминать максимум 1 раз на страницу, с раскрытием связи.
- В каждой статье одна ссылка на главную `/` с анкором "phone verification privacy" или близким вариантом.

## После любой правки

```
python tools/check_site.py
```

Должно быть `0 errors`. Предупреждения о ещё не созданных страницах допустимы.
