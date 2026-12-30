# PLUGINS

Плагины Claude Code для разработки Milon: что ставить, когда, как проверить.
Это инструменты разработки, а не зависимости приложения: в `build.gradle` ничего не попадает.
Статус на 2026-12-30: **установка не отмечена ни для одного плагина** (чек-лист внизу).

## Машины
- **M1 (MacBook Air) — основная машина проекта.** Объём RAM уточнить: `sysctl -n hw.memsize | awk '{print $1/1073741824" GB"}'`.
- **M4** — запасная.
- **NVIDIA DGX Spark** — удалённо по SSH, вспомогательная (см. раздел «DGX Spark» ниже).

Плагины и их бинарники ставятся на каждой машине отдельно (Homebrew, `~/.claude`),
через git они не переносятся.

### Что запускать на M1 в зависимости от памяти
Официально (developer.android.com): Studio — минимум 8 GB, Studio + эмулятор — минимум 16 GB,
рекомендуется 32 GB.

| RAM на M1 | Android Studio | Эмулятор | kotlin-lsp | Проверка UI |
|---|---|---|---|---|
| 8 GB | да, но тесно | нет | по желанию, не одновременно со Studio | реальный телефон по USB / Wi-Fi + Oh My Android |
| 16 GB | да | один AVD, RAM AVD 2 GB | да | эмулятор или телефон + Oh My Android |
| 32 GB+ | да | да | да | как удобнее |

## Сводка
| Плагин | Источник | Когда включать | Решение |
|---|---|---|---|
| kotlin-lsp | Anthropic, `claude-plugins-official` | этап 5 ROADMAP: первый Kotlin-код | ставить на M1 (на 8 GB — по желанию) |
| Oh My Android | сообщество, Anthropic Directory | первый экран UI | ставить на M1 |
| Android Emulator QA Plugin | сообщество, Anthropic Directory | — | запасной вариант, если Oh My Android не заработает |
| github | GitHub, Anthropic Directory | если репо на GitHub и нужны issues/PR | по желанию |
| code-review | Anthropic, Anthropic Directory | работа через PR перед релизом | позже |
| Design | Anthropic, Anthropic Directory | подготовка к Play Store | позже, ради `accessibility-review` |

---

## Общие предусловия (Mac)
- Homebrew. На Apple Silicon он живёт в `/opt/homebrew`; `/opt/homebrew/bin` должен быть
  в `PATH` той оболочки, из которой запускается `claude` (проверить в `~/.zprofile`:
  `eval "$(/opt/homebrew/bin/brew shellenv)"`).
- Java 17+. Отдельно ставить не обязательно — подходит JDK, встроенный в Android Studio:
  ```
  export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
  java -version
  ```
- Android SDK (ставится с Android Studio): `adb version`.

---

## Этап 1 — когда появится Kotlin-код (этап 5 ROADMAP)

### kotlin-lsp
Даёт Claude диагностику типов сразу после правки, переход к определению, поиск
использований, переименование. Сервер — официальный Kotlin LSP от JetBrains, пока
в статусе Alpha. До этапа 5 (Kotlin-кода ещё нет) ставить его незачем.

**Ограничение.** Поддержка Android Gradle Plugin у сервера экспериментальная. В модуле `app`
(Compose, Room, Android SDK) диагностика может быть неполной. В `text/` и `srs/` (чистый
Kotlin) должна работать полностью. Источник истины всё равно `./gradlew testDebugUnitTest`.

**Память.** Сервер — отдельный JVM-процесс на основе IntelliJ; официальной цифры
потребления нет. На 8 GB не держать открытыми одновременно Android Studio и сессию
с kotlin-lsp.

**Установка сервера**
```
brew install JetBrains/utils/kotlin-lsp
which kotlin-lsp        # ожидается /opt/homebrew/bin/kotlin-lsp
```

**Установка плагина** (внутри Claude Code)
```
/plugin marketplace add anthropics/claude-plugins-official   # если ещё не добавлен
/plugin install kotlin-lsp@claude-plugins-official
```
После установки — новая сессия Claude Code (или `/reload-plugins`).

**Проверка**
1. Открыть сессию в корне репозитория.
2. Попросить Claude найти все использования `Tokenizer` / перейти к определению
   `LookupProvider`.
3. Внести заведомую ошибку типа в `text/hebrew/` и убедиться, что Claude видит её без сборки.

**Если не работает**
- `No LSP server available for file type: .kt` — известная проблема плагина. Сначала
  проверить, что `kotlin-lsp` находится из той оболочки, где запущен `claude`
  (частая причина на Mac — `/opt/homebrew/bin` не в `PATH`). Затем перезапустить сессию;
  при необходимости — issues в `anthropics/claude-code`.
- `kotlin-lsp` падает на старте — проверить `JAVA_HOME` и `java -version` (нужно 17+).
- В `app/` диагностика пустая или ложная — ожидаемо из-за экспериментального AGP;
  полагаться на `./gradlew lint` и сборку.

**Не ставить вместе с ним:** KotlinSense, kotlin-lsp от MSApps — дубли на старом
kotlin-language-server; два LSP на `.kt` конфликтуют.

---

## Этап 2 — когда появится первый экран (читалка / карточка слова)

### Oh My Android (M1)
MCP-сервер к macOS-приложению: скриншоты (1 px = 1 dp), дерево UI, тапы и ввод, logcat,
данные приложения, а также переключение локали/RTL, тёмной темы, масштаба шрифта, TalkBack.
Для иврит/английский читалки главный плюс — быстрая проверка start/end и направления
абзацев. Закрывает пункт Definition of done «как проверить на устройстве».
Работает через adb, поэтому подходит и для эмулятора, и для реального телефона
(важно для M1 с 8 GB, где эмулятор не тянуть).

**Предусловия — эмулятор (16 GB+)**
- Образ **arm64-v8a** (на Apple Silicon x86-образы не запускаются), API ≥ 26.
  На 16 GB — один AVD, RAM AVD 2 GB. Проверка: `emulator -list-avds`.

**Предусловия — реальный телефон (любой объём RAM)**
- Android 8.0+ (API 26+), включены «Параметры разработчика» и «Отладка по USB»
  (или «Беспроводная отладка» на Android 11+). Проверка: `adb devices`.

**Общее**
- Голос TTS `he-IL` на устройстве (Настройки → Синтез речи → данные для иврита),
  если проверяется произношение.
- Приложение: `brew install --cask ateymoori/tap/oh-my-android`; при первом запуске
  macOS может попросить разрешения — выдать.

**Установка плагина:** каталог плагинов claude.ai → Anthropic Directory → «Oh My Android»
(или `/plugin` → Discover в Claude Code).

**Проверка**
1. `./gradlew installDebug` на эмулятор или телефон.
2. Попросить Claude открыть приложение, сделать скриншот и показать logcat по пакету.
3. Переключить локаль на иврит → скриншот читалки → отступы и иконки зеркалятся,
   абзацы на английском остаются LTR, на иврите — RTL.
4. Масштаб шрифта 200 % → текст в карточке слова не обрезается.

### Запасной вариант: Android Emulator QA Plugin
Запуск приложения, дерево UI, скриншоты, logcat — без переключения локали/RTL.
Ставить, только если Oh My Android не заработает. Не держать оба одновременно.
Установка: каталог плагинов claude.ai → Anthropic Directory → «Android Emulator QA Plugin».

---

## Этап 3 — по необходимости / перед релизом

### github
Официальный MCP-сервер GitHub: issues, PR, поиск. Нужен, только если задачи ведутся на
GitHub. Для обычного git и `gh` в терминале не требуется.

### code-review
Ревью диффа PR несколькими агентами с оценкой уверенности. Включать, когда изменения
пойдут через PR в ветку релиза.

### Design
Из всего плагина полезны `accessibility-review` и `ux-copy`. В комплекте идут подключения
к Figma, Asana, Jira, Slack, Linear, Notion — не нужны, при установке их не подключать.
Включать перед публикацией в Play Store.

---

## DGX Spark (удалённо)
ARM64 Linux (DGX OS на базе Ubuntu), 20 ядер, 128 GB общей памяти, доступ по SSH.

**Не подходит для:** сборки APK и Android Studio. Google официально не поддерживает
Linux на ARM; `aapt2`, который Gradle скачивает для сборки ресурсов, есть только под
x86-64 Linux. Обходные пути (самосборный `aapt2`) хрупкие — не использовать.

**Подходит для:**
- тестов чистой логики (`text/`, `srs/`), **после** выделения их в JVM-модули Gradle
  (`kotlin("jvm")`, без Android-плагина) — это уже первый кандидат в ARCHITECTURE;
- локальной LLM (OpenAI-совместимый сервер) для отладки промпта и JSON-контракта
  поиска и для оценки версий промпта на наборе слов — без трат на API;
- Python-инструментов: подбор параметров FSRS по `ReviewLogEntity`, подготовка
  офлайн-словаря для v2.

Плагины Claude Code на Spark не нужны, пока там нет Kotlin-кода.

---

## Не нужно
| Плагин | Причина |
|---|---|
| KotlinSense, kotlin-lsp (MSApps) | дубли официального kotlin-lsp |
| i18n Sync | JSON-локали веба, не `strings.xml` |
| asodev | ASO страницы в магазине — этап публикации |
| Bugsee | отчёты о крашах — после выхода в Play Store |

## Чек-лист включения
**M1 (основная)**
- [ ] Узнать RAM: `sysctl -n hw.memsize | awk '{print $1/1073741824" GB"}'` → выбрать строку таблицы выше
- [ ] `/opt/homebrew/bin` в `PATH`, `JAVA_HOME` → JBR Android Studio, `java -version` ≥ 17
- [ ] `brew install JetBrains/utils/kotlin-lsp`, `which kotlin-lsp`
- [ ] `/plugin install kotlin-lsp@claude-plugins-official`, проверка по шагам выше
- [ ] Первый экран готов → телефон с отладкой по USB/Wi-Fi **или** AVD arm64-v8a (16 GB+), голос `he-IL`
- [ ] `brew install --cask ateymoori/tap/oh-my-android` + плагин Oh My Android

**M4 (запасная)**
- [ ] То же для kotlin-lsp при необходимости

- [ ] Обновить статус в начале этого файла
