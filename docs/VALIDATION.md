# Validation status — 0.1.0

Подготовка архива: 8 декабря 2026. Это integration preview, не сертифицированный runtime и не проверенная граница безопасности.

## Что реально выполнено при подготовке

- `python tests/static_check.py` — PASS: YAML parsing, ожидаемая топология, mounts, read-only/capability policy, DSH patch, Bash syntax (`bash -n`). Это статические проверки, не валидация Docker Compose engine.
- `python tests/relay_mock.py` — PASS: локальный nginx 1.26.3, временный HTTP upstream, `nginx -t`, методы и allowlist, подстановка dummy Bearer вместо заголовка клиента, отсутствие Cookie, JSON payload и SSE content. Использовались временные локальные порты и фиктивный ключ. Никакого настоящего FreeLLMAPI/токена/Internet в этом тесте не было. Контейнерный nginx 1.28 не запускался; межконтейнерный DNS и тайминги потокового ответа не проверялись.
- `./lab init` — PASS в временной копии от непривилегированного пользователя: повторный запуск не меняет .env, создан 64-hex encryption key, проверены режимы 0600/0700. Секреты теста удалены вместе с временной копией.
- Конфигурация сверена с официальной документацией FreeLLMAPI, исходными compose/env примерами, DSH CLI/профилем релиза 0.2.2-rc.5 и актуальными provider docs. Версия DSH закреплена, но npm dependency graph не собирался в этой среде.

## Не выполнено (блокер)

В среде подготовки отсутствовал Docker CLI/daemon. Не выполнялись `docker compose config`, build/pull, `up`, проверка реальных сетей/публикации UI, DSH startup/model patch runtime, FreeLLMAPI authentication, live provider inference, выполнение агентных tools и субагентов, тесты PostgreSQL fixture, оценка kernel/container escape. Нельзя утверждать, что стек прошёл end-to-end или защищён от всех угроз. Теги образов не закреплены digest; upstream developer preview может ломать совместимость.

## Acceptance на вашем хосте

1. `./lab init && ./lab gateway`; создать локальный аккаунт и выбрать tool-capable бесплатные маршруты.
2. `./lab auth && ./lab start`; проверить, что все обязательные сервисы running/healthy, UI доступен только локально.
3. `./lab doctor --live` — реальные проверки mounts/policy, relay, GET models, сетевого режима, одного completion и tool-call response.
4. Отправить `prompts/03-smoke.md` в DSH, проверить файл и фактические дочерние сессии/инструменты; проверить usage dashboard, что используется `auto` FreeLLMAPI.
5. `./lab mode isolated && ./lab start && ./lab doctor --live`; убедиться в отсутствии прямого GitHub HTTPS, доступности inference и UI. Отдельно проверить host/LAN firewall в своём окружении.
6. Вернуть нужный режим. Только после этих проверок считать интеграцию рабочей для своих тестов. Если шаг не пройден, диагностировать именно его.

Для локального повторения static tests: Python 3 + PyYAML; для mock test: nginx в PATH. Не нужны реальные ключи.
