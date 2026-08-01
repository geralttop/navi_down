# navi_down

Telegram-бот для скачивания музыки из Spotify, SoundCloud и YouTube Music с редактированием метаданных прямо в чате.

## Возможности

- Скачивание треков, альбомов и плейлистов (Spotify / SoundCloud / YouTube Music)
- Загрузка аудиофайлов, отправленных напрямую в чат
- Редактирование метаданных: исполнитель, название, альбом, жанр, год, обложка
- Тексты песен: Genius, свой запрос, ручная вставка
- Режим общих тегов для альбомов или редактирование каждого трека отдельно
- Сохранение в `data/music/Artist/Album/`
- Библиотека: поиск, прослушивание в чате, удаление, повторное редактирование
- Кнопки меню внизу: Библиотека, Справка, Язык, Отмена
- Интерфейс на русском, беларуской и английском
- Whitelist по Telegram user ID

## Требования

- Python 3.12+ или Docker
- ffmpeg (для конвертации аудио)
- Telegram Bot Token ([@BotFather](https://t.me/BotFather))
- Spotify API credentials ([Spotify Developer Dashboard](https://developer.spotify.com/dashboard))
- Genius API token ([genius.com/api-clients](https://genius.com/api-clients)) — для текстов песен

## Настройка Spotify API

1. Зайди на [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard)
2. Создай приложение (Create app)
3. Скопируй **Client ID** и **Client Secret**
4. Вставь их в `.env`

## Настройка Genius API (тексты песен)

1. Зайди на [genius.com/api-clients](https://genius.com/api-clients)
2. Создай API Client
3. Скопируй **Client Access Token**
4. Добавь в `.env`:

```env
GENIUS_ACCESS_TOKEN=your_token_here
```

## Быстрый старт (локально)

```bash
cp .env.example .env
# Заполни TELEGRAM_BOT_TOKEN, ALLOWED_USER_IDS, SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Убедись, что ffmpeg установлен
python -m bot.main
```

### Как узнать свой Telegram user ID

Напиши боту [@userinfobot](https://t.me/userinfobot) — он пришлёт твой ID. Укажи его в `ALLOWED_USER_IDS`.

## Запуск через Docker

```bash
cp .env.example .env
# Заполни .env

docker compose up --build
```

Музыка сохраняется в `./data/music/` на хосте.

## Использование

1. Отправь боту ссылку на трек/альбом/плейлист или аудиофайл
2. Дождись загрузки
3. Отредактируй метаданные кнопками
4. Нажми **Применить** или **Сохранить**

### Навигация

- Кнопки внизу экрана: **Библиотека**, **Справка**, **Язык**, **Отмена**
- Меню команд Telegram (кнопка «/»): `/start`, `/library`, `/help`, `/language`, `/cancel`
- При первом запуске бот предложит выбрать язык; сменить позже — кнопка **Язык** или `/language`

### Библиотека

- **Библиотека** или `/library` — список треков
- **Поиск** — фильтр по названию, исполнителю, альбому
- **Слушать** — отправить трек в чат
- **Удалить** — удалить файл с диска

### Тексты песен

- **Добавить текст** — автопоиск на Genius
- **Свой запрос** — ручной запрос, если артист на Genius записан иначе
- **Вставить текст** — вставить текст вручную (сообщением или `.txt`)

## Поддерживаемые ссылки

| Платформа | Тип |
|-----------|-----|
| Spotify | `open.spotify.com/track/...` |
| Spotify | `open.spotify.com/album/...` |
| Spotify | `open.spotify.com/playlist/...` |
| SoundCloud | `soundcloud.com/user/track` |
| SoundCloud | `soundcloud.com/user/sets/album` |
| YouTube Music | `music.youtube.com/watch?v=...` |
| YouTube Music | `music.youtube.com/playlist?list=...` |
| YouTube Music | `music.youtube.com/album/...` |
| YouTube | `youtube.com/watch?v=...`, `youtu.be/...` |
| Файл | отправь аудио или документ (.mp3, .flac, .ogg и др.) |

## Скорость загрузки

Альбомы и плейлисты качаются параллельно. Число потоков настраивается в `.env`:

```env
DOWNLOAD_THREADS=4
```

Допустимые значения: 1–8 (по умолчанию 4). Больше — быстрее на альбомах, но выше нагрузка на CPU и риск rate limit от YouTube.

## Ограничения

- Spotify не отдаёт аудио напрямую — spotdl ищет треки на YouTube
- Качество зависит от доступности на YouTube
- Некоторые треки SoundCloud могут быть недоступны

## SoundCloud в Docker

Если в Docker появляется ошибка `Could not resolve host: a-v2.sndcdn.com`:

1. Перезапусти с обновлённым `docker-compose.yml` (там уже прописаны DNS `8.8.8.8` и `1.1.1.1`)
2. Если не помогло — получи client id **на хосте** (не в контейнере):

```bash
source .venv/bin/activate
python -c "from soundcloud import SoundCloud; print(SoundCloud().client_id)"
```

3. Добавь значение в `.env`:

```env
SOUNDCLOUD_CLIENT_ID=полученное_значение
```

4. Перезапусти: `docker compose up --build`

## Структура

```
data/music/          # итоговая библиотека
data/temp/           # временные файлы при загрузке
bot/                 # код бота
docs/future-ideas.md # идеи на будущее
```

## Идеи на будущее

См. [docs/future-ideas.md](docs/future-ideas.md)
