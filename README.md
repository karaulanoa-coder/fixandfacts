# Прототип новостного сайта про ИИ и технологии
Как идёт работа: `collect.py` ищет темы → `write.py` (Gemini) пишет черновик → `gate.py` ловит выдумки и копирование → `photos.py` подбирает фото для обложки → проверка по `REVIEW.md` → `approve.py` → `build.py` собирает сайт.
Gemini сам ничего не публикует: черновики лежат в `content/drafts`, на сайт попадает только `content/posts`.

## Локально
    pip install -r requirements.txt
    python -m pytest tests
    python scripts/build.py && python -m http.server -d dist 8000

## Запуск
1. Создать репозиторий GitHub, загрузить проект в ветку `main`.
2. Settings → Secrets and variables → Actions: секрет `GEMINI_API_KEY`. Ключ никому не присылать.
3. Settings → Pages: источник GitHub Actions, Custom domain `fixandfacts.com`, затем Enforce HTTPS. После подключения домена запустить «Publish site» вручную: сборка сама уберёт `/fixandfacts` из ссылок.
4. `site.json`: `demo: true` держит сайт закрытым от поисковиков. `false` открывает индексацию, включает счётчики и IndexNow.
5. Там же: `email` и `owner` (страницы Contact и About), `analytics.ga4` (G-…), `analytics.cloudflare` (токен), `verify.google` и `verify.bing` (коды подтверждения).

## Что собирается само
`sitemap.xml`, `news-sitemap.xml` (статьи за 48 часов), `rss.xml`, `robots.txt`, `404.html`, иконки, картинки для соцсетей (`og/`), разметка schema.org, ключ IndexNow. Пустые разделы в меню не показываются.
