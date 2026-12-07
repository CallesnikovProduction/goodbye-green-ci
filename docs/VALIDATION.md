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

1. `gbgc init && gbgc gateway`; создать локальный аккаунт и выбрать tool-capable бесплатные маршруты.
2. `gbgc auth && gbgc start`; проверить, что все обязательные сервисы running/healthy, UI доступен только локально.
3. `gbgc doctor --live` — реальные проверки mounts/policy, relay, GET models, сетевого режима, одного completion и tool-call response.
4. Отправить `prompts/03-smoke.md` в DSH, проверить файл и фактические дочерние сессии/инструменты; проверить usage dashboard, что используется `auto` FreeLLMAPI.
5. `gbgc mode isolated && gbgc start && gbgc doctor --live`; убедиться в отсутствии прямого GitHub HTTPS, доступности inference и UI. Отдельно проверить host/LAN firewall в своём окружении.
6. Вернуть нужный режим. Только после этих проверок считать интеграцию рабочей для своих тестов. Если шаг не пройден, диагностировать именно его.

Для локального повторения static tests: Python 3 + PyYAML; для mock test: nginx в PATH. Не нужны реальные ключи.

## 0.2.0 cross-platform overlay

Ниже — отдельная верификация обновления; результаты 0.1.0 выше относятся к исходному архиву, не к новой Docker-сборке.

- Структурный тест YAML/mounts/permissions, `bash -n` для Linux/внутриконтейнерных скриптов, Python compilation и 6 тестов CLI (`python3 tests/test_cli.py`) — PASS в Linux с mock Docker calls, включая миграцию .env, глобальный launcher из другой папки, выбор сети и JDK, auth и UTF-8 stdin для headless. Секреты теста фиктивные, внешние запросы отсутствуют.
- Проверки Windows PATH/registry, `.cmd`, NTFS mounts, Docker Desktop/WSL, полный build и real DSH/FreeLLMAPI не выполнялись. Не считать Windows проверенным runtime. Docker daemon и Windows отсутствуют в среде подготовки. Проверка языка выполняется при `gbgc doctor` после сборки: Java 8/17/21/25, Maven, Kotlin, Cargo, Ruby/Bundler, Python venv, Node.
- Kotlin compiler загружается с закреплённого upstream release по HTTPS; SHA/digest не закреплены. Теги Temurin, Rust и другие mutable. Для строгой воспроизводимости зафиксируйте digests после успешной сборки.
- Windows: дополнительно проверьте `Get-Command gbgc`, запуск из другой папки, доступность `http://127.0.0.1:3080`, запись файла агентом в `workspace`, отсутствие доступа к host profile, оба сетевых режима, реальный smoke prompt. На NTFS проверьте права секретов (ACL), не считайте Linux `chmod` переносимым.
