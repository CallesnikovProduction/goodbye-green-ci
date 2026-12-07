# Диагностика

Сначала `./lab status`, затем `./lab logs agent`, `./lab logs relay`, `./lab logs freellmapi`. Выход из просмотра — Ctrl+C. Логи могут содержать секреты или исходный код; не публикуйте целиком.

| Симптом | Проверка / решение |
|---|---|
| Docker permission denied | `docker info` обычным пользователем. Установите Compose v2; проверьте права и контекст Docker. Не запускайте lab через sudo. |
| Port already allocated | Измените `GATEWAY_PORT` / `HARNESS_PORT` в `.env`, `./lab down`, `./lab start`. Старый FreeLLMAPI не трогайте. |
| ENCRYPTION_KEY missing | `./lab init`; если .env уже есть с пустым ключом и это первый старт, заполните случайным 64-hex ключом. Не меняйте ключ существующего gateway. |
| 401/403 в inference | Скопируйте unified key именно из dashboard этого gateway, повторите `./lab auth`. Убедитесь, что локальный gateway создан и имеет модель/провайдера. |
| 429/5xx/timeout | Проверьте FreeLLMAPI dashboard, quotas, fallback и провайдеров; снизьте число субагентов. Relay тоже ограничивает RPM и одновременные запросы. |
| Agent build: npm error | Проверьте доступ к registry, точную версию `DSH_VERSION`, npm dependency errors. Не используйте случайный сторонний пакет `dsh`; upstream preview может требовать обновления. |
| Agent не стартует | Проверьте логи, `dsh --version`, входной patch, место на диске, память. Если это первая инициализация DSH, начните с internet mode. |
| UI не открывается | Проверьте `ui` и `agent`, localhost-порт, DSH startup/auth URL. DSH слушает 3081 внутри контейнера, не публикуйте его напрямую. |
| Модель не видна | `./lab doctor`; проверьте `config/harness.patch.yml`. Версии DSH могут менять схему. В UI Settings → Models → Custom model API, ID `freellmapi`, base URL `http://relay:8080/v1`, OpenAI Chat Completions, key `local-sandbox-not-a-secret`, model `auto`, text, 32768 context, 4096 max output. Используйте именно dummy key. Если внешний --patch перезаписывает UI настройки, исправьте сам patch. |
| Всё ещё запрашивает подтверждения | Новая сессия и preset `Danger full access`; headless задаёт `--permission-mode danger-full-access --approval-policy never`. Сохранённые сессии могут иметь старую политику. Не отключайте Docker seccomp/LSM для этого. |
| Ответы без tool calls | Модель может не справляться с инструментами или streaming schema. Смените активную цепочку в FreeLLMAPI на tool-capable models, прогоните smoke. Не считайте успешное текстовое completion доказательством. |
| Git/Maven/Gradle без интернета | `./lab mode internet && ./lab start`. В isolated mode используйте локальные кеши; запуск сборки с сетью возможен в internet mode. |
| Read-only filesystem при apt | Это намеренно; добавьте пакет в Dockerfile и пересоберите `./lab build`. Для Python venv/npm используйте workspace или sandbox HOME. |
| JVM требует другую версию | Измените stage `eclipse-temurin:25-jdk-noble` и JAVA_HOME при необходимости; пересоберите. Используйте Gradle wrapper, совместимый с JDK. |
| Testcontainers не работает | Docker socket специально недоступен. Используйте заранее запущенную fixture или отдельную доверенную VM для таких тестов. |

Для ручного исследования конфигурации (не печатать содержимое в чат):

```bash
./lab shell
dsh --version
java -version
mvn -version
curl -fsS http://relay:8080/healthz
curl -fsS http://relay:8080/v1/models | jq '.data | length'
exit
```

Для просмотра итогового compose без раскрытия encryption key используйте `docker compose ... config -q` (команда `doctor` делает это). Не публикуйте полный `docker compose config` / `docker inspect freellmapi`: они могут содержать секреты.

Если нужно обратиться к issue tracker: [DSH discussions](https://github.com/deepseek-ai/deepseek-harness/discussions), [FreeLLMAPI issues](https://github.com/tashfeenahmed/freellmapi/issues). Приведите версии, конкретную ошибку и sanitized reproduction, без ключей и сессионных URL.
