# Диагностика

Сначала `gbgc status`, затем `gbgc logs agent`, `gbgc logs relay`, `gbgc logs freellmapi`. Выход из просмотра — Ctrl+C. Логи могут содержать секреты или исходный код; не публикуйте целиком.

| Симптом | Проверка / решение |
|---|---|
| Docker permission denied | `docker info` обычным пользователем. Установите Compose v2; проверьте права и контекст Docker. Не запускайте lab через sudo. |
| Port already allocated | Измените `GATEWAY_PORT` / `HARNESS_PORT` в `.env`, `gbgc down`, `gbgc start`. Старый FreeLLMAPI не трогайте. |
| ENCRYPTION_KEY missing | `gbgc init`; если .env уже есть с пустым ключом и это первый старт, заполните случайным 64-hex ключом. Не меняйте ключ существующего gateway. |
| 401/403 в inference | Скопируйте unified key именно из dashboard этого gateway, повторите `gbgc auth`. Убедитесь, что локальный gateway создан и имеет модель/провайдера. |
| 429/5xx/timeout | Проверьте FreeLLMAPI dashboard, quotas, fallback и провайдеров; снизьте число субагентов. Relay тоже ограничивает RPM и одновременные запросы. |
| Agent build: npm error | Проверьте доступ к registry, точную версию `DSH_VERSION`, npm dependency errors. Не используйте случайный сторонний пакет `dsh`; upstream preview может требовать обновления. |
| Agent не стартует | Проверьте логи, `dsh --version`, входной patch, место на диске, память. Если это первая инициализация DSH, начните с internet mode. |
| UI не открывается | Проверьте `ui` и `agent`, localhost-порт, DSH startup/auth URL. DSH слушает 3081 внутри контейнера, не публикуйте его напрямую. |
| Модель не видна | `gbgc doctor`; проверьте `config/harness.patch.yml`. Версии DSH могут менять схему. В UI Settings → Models → Custom model API, ID `freellmapi`, base URL `http://relay:8080/v1`, OpenAI Chat Completions, key `local-sandbox-not-a-secret`, model `auto`, text, 32768 context, 4096 max output. Используйте именно dummy key. Если внешний --patch перезаписывает UI настройки, исправьте сам patch. |
| Всё ещё запрашивает подтверждения | Новая сессия и preset `Danger full access`; headless задаёт `--permission-mode danger-full-access --approval-policy never`. Сохранённые сессии могут иметь старую политику. Не отключайте Docker seccomp/LSM для этого. |
| Ответы без tool calls | Модель может не справляться с инструментами или streaming schema. Смените активную цепочку в FreeLLMAPI на tool-capable models, прогоните smoke. Не считайте успешное текстовое completion доказательством. |
| Git/Maven/Gradle без интернета | `gbgc mode internet && gbgc start`. В isolated mode используйте локальные кеши; запуск сборки с сетью возможен в internet mode. |
| Read-only filesystem при apt | Это намеренно; добавьте пакет в Dockerfile и пересоберите `gbgc build`. Для Python venv/npm используйте workspace или sandbox HOME. |
| JVM требует другую версию | Измените stage `eclipse-temurin:25-jdk-noble` и JAVA_HOME при необходимости; пересоберите. Используйте Gradle wrapper, совместимый с JDK. |
| Testcontainers не работает | Docker socket специально недоступен. Используйте заранее запущенную fixture или отдельную доверенную VM для таких тестов. |

Для ручного исследования конфигурации (не печатать содержимое в чат):

```bash
gbgc shell
dsh --version
java -version
mvn -version
curl -fsS http://relay:8080/healthz
curl -fsS http://relay:8080/v1/models | jq '.data | length'
exit
```

Для просмотра итогового compose без раскрытия encryption key используйте `docker compose ... config -q` (команда `doctor` делает это). Не публикуйте полный `docker compose config` / `docker inspect freellmapi`: они могут содержать секреты.

Если нужно обратиться к issue tracker: [DSH discussions](https://github.com/deepseek-ai/deepseek-harness/discussions), [FreeLLMAPI issues](https://github.com/tashfeenahmed/freellmapi/issues). Приведите версии, конкретную ошибку и sanitized reproduction, без ключей и сессионных URL.

## Windows / JDK toolchains (0.2.0)

- `gbgc` не найден: `.\gbgc.cmd install` из корня, затем `$env:Path += ";$env:LOCALAPPDATA\goodbye-green-ci\bin"`; проверьте `Get-Command gbgc`. Если установлено несколько копий, launcher указывает на последнюю зарегистрированную. Не удаляйте проект, пока он зарегистрирован.
- `Docker must be in Linux containers mode`: запустите Docker Desktop, выберите Linux containers / WSL 2, убедитесь, что `docker info --format '{{.OSType}}'` возвращает linux.
- Windows bind mount permission denied: держите папку в локальном пользовательском профиле; проверьте NTFS ACL, Docker Desktop и доступ к диску. Если проблема сохраняется, используйте ext4 внутри WSL и Linux-вариант. Не снимайте non-root и `read_only` ради обхода.
- Неверный JDK: `gbgc java 21`, затем `gbgc start`; для одной команды внутри sandbox — `with-java 21 mvn test`. `gbgc shell --java 8` открывает дочерний shell на Java 8. Для Gradle на NTFS используйте `bash ./gradlew` и LF в wrapper. `doctor` проверяет минимальную компиляцию, а не совместимость всех версий Gradle, Kotlin или Maven-плагинов.
- Rust: установлена одна стабильная версия из `rust:1-slim-trixie`; для проектов, которым нужна другая, расширьте Dockerfile. `cargo` использует writable sandbox HOME. Ruby gems не устанавливайте системно через sudo; используйте `gem install` или `bundle install` в sandbox.
