# Прототип новостного сайта про ИИ и технологии
Как идёт работа: `collect.py` ищет темы → `write.py` (Gemini) пишет черновик → `gate.py` ловит выдумки и копирование → проверка по `REVIEW.md` → `approve.py` → `build.py` собирает сайт.
Gemini сам ничего не публикует: черновики лежат в `content/drafts`, на сайт попадает только `content/posts`.

## Локально
    pip install -r requirements.txt
    python -m pytest tests
    python scripts/build.py && python -m http.server -d dist 8000

## Запуск
1. Создать репозиторий GitHub, загрузить проект в ветку `main`.
2. Settings → Secrets and variables → Actions: секрет `GEMINI_API_KEY`. Ключ никому не присылать.
3. Settings → Pages: источник GitHub Actions. Нужен свой домен: ссылки на сайте идут от корня.
4. `site.json`: пока `url` указывает на адрес GitHub Pages. После покупки домена поставить `https://fixandfacts.com`, указать его в Settings → Pages → Custom domain и настроить DNS. `demo: true` держит сайт закрытым от поисковиков.
5. Перед открытием удалить или перепроверить 4 демо-статьи и `data/board.json` (снимок трендов за 23.12.2026, сам не обновляется).
