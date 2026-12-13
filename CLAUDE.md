# Правила для правок сайта phoneprivacylab.com

Статический сайт на чистых HTML, CSS и JS. **Править только `src/`.** Папку `site/` собирает `tools/build.py`, руками её не трогать. Cloudflare выкладывает `site/` после каждого коммита в `main`.

## Как устроена публикация

- `src/` содержит все страницы, включая статьи, которые ещё не вышли.
- Дата выхода статьи = `"datePublished"` в её JSON-LD (и та же дата в byline и `article:published_time`).
- `python tools/build.py` копирует `src/` в `site/`, но кладёт только статьи с датой <= сегодня (UTC). Ссылки на невышедшие статьи он убирает сам: карточки-анонсы исчезают, ссылки в тексте становятся обычным текстом, «Read next» сокращается.
- Счётчики считаются сами: `<strong data-count="articles">` на главной (число вышедших статей) и `<p data-count="topic:<тема>">` на /blog/. Руками цифры не менять.
- Версии CSS/JS (`?v=`) build.py ставит сам по содержимому файлов.
- GitHub Action `.github/workflows/publish.yml` запускает сборку каждый день в 13:00 UTC и при каждом пуше в `src/` или `tools/`, коммитит `site/`.
- График: по 2 статьи в день. Новой статье ставить дату следующего свободного дня.

## Структура

```
src/
├── index.html                      главная, ключ "phone verification privacy"
├── about/, about/methodology/, published/, contact/, privacy-policy/, terms/, disclaimer/, newsletter/
├── blog/index.html, blog/topic/<тема>/index.html, blog/<slug>/index.html
├── research/, research/phone-verification-requirements/ (база платформ), resources/ (глоссарий), search/
├── css/  tokens.css, base.css, layout.css, components.css, article.css, design.css (визуальный слой), print.css
├── js/   main.js (точка входа), theme.js, nav.js, database.js, forms.js, search.js
├── img/, _headers (заголовки безопасности; сайт открыт для индексации с 2026-12-10), robots.txt, search-index.json
site/                               собранный сайт (генерируется, не править)
tools/build.py                      сборка src -> site, расписание, счётчики, sitemap/rss
tools/check_site.py                 проверка (по умолчанию src/; `python tools/check_site.py site` для собранного)
tools/check_links.py                проверка внешних ссылок (BLOCKED = сайт не пускает роботов, проверить в браузере)
tools/build_feeds.py                sitemap.xml и rss.xml (вызывается из build.py)
tools/monitor_sources.py            ежедневная проверка источников базы (состояние в data/)
```

## Обязательные правила

1. **URL со слэшем на конце**: внутренние ссылки только вида `href="/contact/"`, `href="/blog/sim-swap-protection/"`. Без `.html`, без `index.html`. Главная: `href="/"`.
2. **Новая страница** = папка с `index.html` в `src/`: `src/about/index.html` → `/about/`. Шапку, подвал и `<head>` копировать с существующей страницы того же типа (статья: любая из `src/blog/*/index.html`; простая страница: `src/contact/index.html`).
3. **В каждой странице**: один `<h1>`, уникальные `<title>` (до 60 символов) и `meta description` (120-155 символов), `canonical` с полным URL и слэшем на конце (`https://phoneprivacylab.com/about/`), `og:url` такой же.
4. **Инлайн-скрипт темы в `<head>` не менять.** Его SHA-256 прописан в CSP в `src/_headers`; если скрипт изменить, браузер его заблокирует. Другие инлайн-скрипты не добавлять: только файлы в `src/js/`.
5. **Сторонние скрипты, шрифты, трекеры и cookies не добавлять** (единственное исключение: Google Analytics 4 в `src/js/consent.js`, грузится только после согласия в баннере; ID в константе `GA_ID`) (сайт о приватности, это часть позиционирования). Новый внешний сервис = добавить его домен в CSP в `src/_headers`.
6. **Новая статья**: дата выхода в JSON-LD и byline, запись в `src/search-index.json`, ссылки на неё минимум из 2 существующих статей и из темы блога. Затем `python tools/build.py` и `python tools/check_site.py site`.
7. **Бренд пишется `smsfast.com`** (строчными, как домен), не "SMSFAST" и не "SMSFAST.com". Не начинать с него предложение. У автора на smsfast.com больше 30 гайдов ("30+").
8. **Внешние ссылки** только на авторитетные первоисточники и только рабочие (200). После правок: `python tools/check_links.py`.
9. **Тексты**: грамотный американский английский уровня носителя; вычитывать каждую новую страницу.
10. **Даты показываются только в статьях блога** (byline и карточки статей; даты в карточках build.py берёт из статьи). На остальных страницах никаких "Last updated", "checked on", датированных changelog.
11. **Рассылки нет.** Формы подписки не добавлять. Связь только по почте g.daniel.moore@gmail.com: кнопки mailto и форма на /contact/ (открывает почтовую программу посетителя, `data-mailto`).
12. **RSS** остаётся файлом `/rss.xml` для читалок (ссылка в `<head>`), но в подвале не показывается.
14. **Видео YouTube** (раздел /videos/ и блоки "Videos on this topic" на страницах тем), полностью автоматически:
    - Action "Find and publish videos" (каждый день 07:00 UTC): `tools/fetch_videos.py` ищет через YouTube Data API по запросам из `data/video-config.json` и проверяет каждое видео по правилам (тема, стоп-слова, чёрный список каналов, длина, язык, просмотры >= 5 000, подписчики >= 10 000 кроме `trusted_channels`), прошедшие ставит в очередь `data/video-queue.json` по рейтингу.
    - `tools/publish_videos.py` каждый день публикует 3 лучших из очереди (не больше 1 на тему) в `data/videos.json` и сайт пересобирается.
    - Комментарий Daniel: поле `note` (1-3 предложения). Убрать видео с сайта = удалить запись из `data/videos.json`. Поставить ролик первым в очередь = `"priority": 100`.
    - Секрет `YOUTUBE_API_KEY` в GitHub. Плеер грузится только по клику (youtube-nocookie.com).13. **База платформ**: `tools/monitor_sources.py` каждый день (Action "Monitor database sources") проверяет страницы-источники и открывает issue, если страница изменилась или сломалась. WhatsApp, Telegram и Uber роботов не пускают, их проверять вручную. После правки строки базы ничего в data/ трогать не нужно.
**Не удалять `src/googled0a332dc270558d5.html`**: это подтверждение сайта в Google Search Console (ресурс https://phoneprivacylab.com/, подтверждён 2026-12-13).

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
- Автор: Daniel Moore, Privacy & SMS Verification Researcher, **автор** Phone Privacy Lab (не "founder"). Он также пишет гайды для smsfast.com (30+).
- **Запрещены как целевые ключи** (Title, H1, URL, анкоры): "receive SMS online", "temporary phone numbers", "virtual numbers for verification". Это коммерческие запросы SMSFAST.com. SMSFAST упоминать максимум 1 раз на страницу, с раскрытием связи.
- В каждой статье одна ссылка на главную `/` с анкором "phone verification privacy" или близким вариантом.

## После любой правки (в src/)

```
python tools/check_site.py
python tools/build.py
python tools/check_site.py site
```

Должно быть `0 errors` в обоих проверках. В src/ допустимы предупреждения о ещё не созданных страницах; в site/ битых ссылок быть не должно.
