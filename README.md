# phoneprivacylab.com

Экспертный блог Daniel Moore о приватности телефонного номера. Статический сайт (HTML, CSS, JS), хостинг Cloudflare, код в этом репозитории. Правила правок для людей и для Claude: [CLAUDE.md](CLAUDE.md).

## Что готово

| Страница | URL |
|---|---|
| Главная (phone verification privacy) | `/` |
| Контакты | `/contact/` |
| Privacy Policy | `/privacy-policy/` |
| 9 статей | `/blog/<slug>/` |
| 404 | любая несуществующая страница |

Статьи: phone-number-privacy, why-platforms-ask-for-your-phone-number, what-can-someone-do-with-your-phone-number, sim-swap-protection, sms-2fa-vs-authenticator-apps, voip-vs-non-voip-numbers, second-number-for-sign-ups, remove-phone-number-from-data-brokers, recycled-phone-numbers.

## Сайт закрыт от индексации

В `site/_headers` стоит `X-Robots-Tag: noindex`: посетители сайт видят, поисковики не индексируют. Открыть, когда готовы домен, фото автора и страницы About, Disclaimer, Blog: удалить строку `X-Robots-Tag: noindex` и отправить `https://phoneprivacylab.com/sitemap.xml` в Google Search Console.

## Нужно до запуска

1. **Форма контактов:** зарегистрировать форму в Formspree (или другом сервисе) и заменить `YOUR_FORM_ID` в `site/contact/index.html`. Если сервис другой, поменять домен `formspree.io` в CSP в `site/_headers`.
2. **Рассылка:** заменить `action="/api/subscribe/"` на главной на endpoint Buttondown или ConvertKit и добавить его домен в `connect-src` и `form-action` в `site/_headers`.
3. **Фото автора:** заменить `site/img/daniel-moore.svg`.
4. **OG-картинка:** добавить `site/img/og-home.png` 1200×630.
5. **Privacy Policy:** указать названия сервисов формы и рассылки, подтвердить срок хранения писем (сейчас 24 месяца), показать юристу.
6. **Страницы, на которые уже есть ссылки:** about, about/methodology, blog и 6 тем, research, research/phone-verification-requirements, published, newsletter, resources, disclaimer, terms, search и 4 статьи с главной. Список выводит `python tools/check_site.py`.
7. **FCC:** правила против SIM swap начинают действовать в декабре 2026 года; после 18.12.2026 поправить формулировки на главной и в статье sim-swap-protection.
