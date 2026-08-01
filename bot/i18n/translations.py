from __future__ import annotations

from bot.i18n.store import DEFAULT_LANG, SUPPORTED_LANGS, language_store

MESSAGES: dict[str, dict[str, str]] = {
    "ru": {
        "menu.library": "Библиотека",
        "menu.help": "Справка",
        "menu.cancel": "Отмена",
        "menu.language": "Язык",
        "cmd.start": "Главное меню",
        "cmd.library": "Библиотека",
        "cmd.help": "Справка",
        "cmd.cancel": "Отменить операцию",
        "cmd.language": "Язык интерфейса",
        "lang.pick": "Выбери язык интерфейса:",
        "lang.changed": "Язык изменён на {language}.",
        "lang.ru": "Русский",
        "lang.be": "Беларуская",
        "lang.en": "English",
        "welcome.body": (
            "Привет! Отправь ссылку на трек, альбом или плейлист "
            "из Spotify, SoundCloud или YouTube Music.\n"
            "Или просто пришли аудиофайл.\n\n"
            "После загрузки можно отредактировать метаданные "
            "и сохранить файл в библиотеку.\n\n"
            "Используй кнопки меню внизу или команды:\n"
            "/library — библиотека\n"
            "/help — справка\n"
            "/cancel — отменить операцию"
        ),
        "welcome.library_count": "\n\nВ библиотеке: {count} {tracks}.",
        "welcome.quick_access": "Быстрый доступ:",
        "help.body": (
            "Как пользоваться:\n\n"
            "1. Отправь ссылку Spotify, SoundCloud или YouTube Music\n"
            "   — или пришли аудиофайл напрямую\n"
            "2. Дождись загрузки\n"
            "3. Отредактируй метаданные кнопками\n"
            "4. Нажми «Применить» для сохранения\n\n"
            "Библиотека:\n"
            "• Кнопка «Библиотека» или /library\n\n"
            "Тексты песен:\n"
            "• «Добавить текст» — поиск на Genius\n"
            "• «Вставить текст» — вручную\n"
            "• «Свой запрос» — другой запрос к Genius\n\n"
            "Кнопка «Отмена» или /cancel — отменить операцию"
        ),
        "common.session_expired": "Сессия истекла.",
        "common.session_expired_link": "Сессия истекла. Отправь ссылку заново.",
        "common.open_library_again": "Открой библиотеку заново: /library",
        "common.open_library": "Открой библиотеку: /library",
        "common.cancel": "Отмена",
        "common.ok": "Ок",
        "common.yes": "Да",
        "common.no": "Нет",
        "common.yes_delete": "Да, удалить",
        "common.save": "Сохранить",
        "common.apply": "Применить",
        "common.saving": "Сохраняю...",
        "common.loading": "Загружаю...",
        "common.skipped": "Пропущено",
        "common.error_save": "Ошибка при сохранении.",
        "common.track_not_found": "Трек не найден",
        "common.file_not_found": "Файл не найден",
        "common.no_active_track": "Нет активного трека.",
        "common.operation_cancelled": "Операция отменена.",
        "link.unknown": (
            "Не распознал ссылку. Отправь Spotify / SoundCloud / "
            "YouTube Music или аудиофайл."
        ),
        "file.busy": "Сейчас идёт другая операция. Заверши её или нажми «Отмена» в меню.",
        "dl.conflict": (
            "Сейчас идёт другая операция.\n"
            "Заменить текущую?"
        ),
        "dl.replace": "Заменить",
        "dl.link_not_found": "Ссылка не найдена",
        "dl.link_invalid": "Некорректная ссылка",
        "dl.replacing": "Заменяю текущую операцию...",
        "dl.link_cancelled": "Новая ссылка отменена.",
        "dl.downloading": "Загрузка {current}/{total}: {title}",
        "dl.downloaded": "Загружено: {count} {tracks} ({label})",
        "dl.download_error": "Ошибка: {error}",
        "dl.download_failed": "Не удалось скачать треки.",
        "dl.unexpected_error": "Произошла непредвиденная ошибка при загрузке.",
        "dl.partial": (
            "Загружено {downloaded}/{total} {tracks}.\n\n"
            "Не удалось скачать:\n{failed_list}"
        ),
        "dl.all_failed": "Не удалось скачать ни одного трека.\n\n{failed_list}",
        "dl.retry_failed": "🔄 Повторить",
        "dl.skip_failed": "⏭ Пропустить",
        "dl.retrying": "Повтор {current}/{total}: {title}",
        "dl.save_failed_prompt": "Сохранить {count} неудавшихся треков в файл?",
        "dl.save_failed_yes": "Да, сохранить",
        "dl.save_failed_no": "Нет",
        "dl.save_failed_done": "Неудавшиеся треки сохранены в failed_tracks.json",
        "dl.getting_audio": "Получаю аудиофайл...",
        "dl.getting_file": "Получаю файл...",
        "dl.type.track": "трек",
        "dl.type.album": "альбом",
        "dl.type.playlist": "плейлист",
        "dl.type.file": "файл",
        "library.title": "📚 Библиотека ({count} {tracks})",
        "library.search_active": "\nПоиск: «{query}»",
        "library.page": "Страница {current}/{total}",
        "library.select": "Выбери трек для редактирования:",
        "library.empty": "Библиотека пуста. Сначала скачай треки по ссылке.",
        "library.closed": "Библиотека закрыта.",
        "library.search_prompt": "Введи название, исполнителя или альбом для поиска:",
        "library.search_none": "По запросу «{query}» ничего не найдено.",
        "library.search_invalid": "Отправь текстовый запрос для поиска.",
        "library.refreshed": "Обновлено",
        "library.search_cleared": "Поиск сброшен",
        "library.file_removed": "Файл удалён. Обнови список.",
        "library.editing": "Редактирование:\n`{path}`",
        "library.search": "Поиск",
        "library.reset": "Сбросить",
        "library.refresh": "Обновить",
        "library.close": "Закрыть",
        "library.to_library": "К библиотеке",
        "meta.field.title": "Название",
        "meta.field.artist": "Исполнитель",
        "meta.field.album": "Альбом",
        "meta.field.genre": "Жанр",
        "meta.field.year": "Год",
        "meta.field.cover": "Обложка",
        "meta.field.track_number": "№ трека",
        "meta.card.track_number": "🔢 Трек #: {value}",
        "meta.invalid_track_number": "Введи целое число от 1 и выше.",
        "meta.track_number_common_hint": "Номер трека редактируется в режиме «По трекам».",
        "meta.card.edit_header": "✏️ Редактирование сохранённого трека\n\n",
        "meta.card.track_header": "Трек {current}/{total}\n\n",
        "meta.card.album_header": "Альбом ({count} треков) — общие теги\n\n",
        "meta.card.no_data": "Нет данных о треке.",
        "meta.card.title": "🎵 Название: {value}",
        "meta.card.artist": "👤 Исполнитель: {value}",
        "meta.card.album": "💿 Альбом: {value}",
        "meta.card.genre": "🏷 Жанр: {value}",
        "meta.card.year": "📅 Год: {value}",
        "meta.card.cover": "🖼 Обложка: {value}",
        "meta.card.lyrics": "📝 Текст: {value}",
        "meta.yes": "есть",
        "meta.no": "нет",
        "meta.dash": "—",
        "meta.lyrics.add": "Добавить текст",
        "meta.lyrics.update": "Обновить текст",
        "meta.lyrics.paste": "Вставить текст",
        "meta.lyrics.status_none": "нет",
        "meta.lyrics.status_count": "есть у {count}/{total} треков",
        "meta.lyrics.status_chars": "есть ({count} симв.)",
        "meta.mode.per_track": "По трекам",
        "meta.mode.common": "Общие теги",
        "meta.mode.label": "Режим: {mode}",
        "meta.mode.per_track_alert": "Режим: по трекам",
        "meta.mode.common_alert": "Режим: общие теги",
        "meta.play": "Слушать",
        "meta.delete": "Удалить",
        "meta.sending": "Отправляю...",
        "meta.delete_prompt": (
            "Удалить трек «{label}»?\n"
            "Файл будет удалён с диска без возможности восстановления."
        ),
        "meta.delete_failed": "Не удалось удалить файл.",
        "meta.deleted": "Удалено:\n`{path}`",
        "meta.delete_cancelled": "Удаление отменено.",
        "meta.deleted_alert": "Удалено",
        "meta.library_empty": "Библиотека пуста.",
        "meta.saved_file": "Сохранено в файл.",
        "meta.updated_apply": "Обновлено. Нажми «Применить» для сохранения в файл.",
        "meta.lyrics_saved_file": "Текст сохранён в файл.",
        "meta.lyrics_added_apply": "Текст добавлен. Нажми «Применить» для сохранения в файл.",
        "meta.paste_album_hint": (
            "Для альбома переключись в режим «По трекам», "
            "чтобы вставить текст конкретному треку."
        ),
        "meta.paste_prompt": (
            "Пришли текст песни для «{title}» одним сообщением\n"
            "или отправь .txt файл."
        ),
        "meta.paste_invalid": "Пришли текст сообщением или .txt файл.",
        "meta.paste_empty_file": "Файл пустой. Пришли текст с содержимым.",
        "meta.paste_invalid_type": "Пришли текст песни сообщением или .txt файлом.",
        "meta.paste_empty": "Текст не может быть пустым.",
        "meta.paste_error": "Ошибка при сохранении текста.",
        "meta.cover_prompt": "Пришли изображение обложки (как фото).",
        "meta.field_prompt": "Введи новое значение для поля «{field}»:",
        "meta.cover_saved": "Обложка сохранена в файл.",
        "meta.cover_updated": "Обложка обновлена. Нажми «Применить» для сохранения в файл.",
        "meta.cover_invalid": "Пришли обложку как фото (не файл и не текст).",
        "meta.edit_cancelled": "Редактирование отменено.",
        "meta.saved_path": "Сохранено:\n`{path}`",
        "meta.saved_many": "Сохранено {count} треков:\n{lines}{extra}",
        "meta.saved_extra": "\n... и ещё {count} файлов",
        "lyrics.custom_hint": (
            "Введи запрос для Genius, например:\n"
            "Психопатия Miyagi Andy Padna"
        ),
        "lyrics.overwrite_prompt": "У некоторых треков уже есть текст. Что сделать?",
        "lyrics.replace_prompt": "У трека уже есть текст. Заменить?",
        "lyrics.only_empty": "Только пустые",
        "lyrics.replace_all": "Заменить все",
        "lyrics.replace": "Заменить",
        "lyrics.cancelled": "Добавление текста отменено.",
        "lyrics.backlog.prompt_on_apply": "Сохранено. {count} треков без текста. Добавить в очередь?",
        "lyrics.backlog.scan_prompt": "В библиотеке {count} треков без текста. Добавить в очередь?",
        "lyrics.backlog.added": "Добавлено {count} треков в lyrics_backlog.json",
        "lyrics.backlog.none": "Все треки уже с текстами или уже в очереди.",
        "lyrics.backlog.yes": "Да, добавить",
        "lyrics.backlog.no": "Нет",
        "library.lyrics_queue": "Треки без текста",
        "cmd.lyrics_queue": "Очередь текстов",
        "lyrics.search_expired": "Сессия поиска истекла. Начни заново.",
        "lyrics.query_empty": "Запрос не может быть пустым.",
        "lyrics.searching_query": "Ищу по запросу: {query}...",
        "lyrics.searching": "Ищу текст: {title}...",
        "lyrics.not_found_query": "Ничего не найдено. Попробуй другой запрос.",
        "lyrics.query_invalid": "Отправь текстовый запрос для поиска на Genius.",
        "lyrics.candidate_missing": "Вариант не найден",
        "lyrics.loading": "Загружаю текст...",
        "lyrics.error": "Ошибка: {error}",
        "lyrics.save_error": "Ошибка сохранения: {error}",
        "lyrics.pick_header": "Выбери вариант для «{title}»:\nЛучшее совпадение: {score}%",
        "lyrics.pick_title": "Варианты с Genius:",
        "lyrics.not_found": "Текст не найден на Genius: {title}",
        "lyrics.try_custom": "Попробуй свой запрос:",
        "lyrics.custom_query": "Свой запрос",
        "lyrics.skip": "Пропустить",
        "lyrics.mode_empty": "Режим: только пустые",
        "lyrics.mode_all": "Режим: заменить все",
        "lyrics.confirm_mode_prompt": "Как добавлять тексты?",
        "lyrics.auto_mode": "Авто — без подтверждения",
        "lyrics.interactive_mode": "С подтверждением",
        "lyrics.auto_mode_selected": "Режим: авто — без подтверждения",
        "lyrics.interactive_mode_selected": "Режим: с подтверждением",
        "lyrics.manual_remaining": (
            "Не удалось добавить текст для:\n{titles}\n\n"
            "Обработай эти треки вручную — переключись в режим «по трекам» "
            "или добавь текст для каждого отдельно."
        ),
        "lyrics.progress.header": "Тексты песен: {done}/{total}",
        "lyrics.progress.stats": (
            "Найдено: {found} | Пропущено: {skipped} | Не найдено: {not_found}"
        ),
        "lyrics.progress.now": "Сейчас: {title}",
        "lyrics.progress.searching": "Ищу на Genius...",
        "lyrics.progress.skipped_has": "Пропущено (уже есть текст): {title}",
        "lyrics.progress.error": "Ошибка: {error}",
        "lyrics.progress.not_found": "Не найдено: {title}",
        "lyrics.progress.low_score": "Пропущено (низкое совпадение {score}%): {title}",
        "lyrics.progress.added": "Добавлено: {title} ({score}%)",
        "lyrics.progress.awaiting": "Ожидает выбора: {title}",
        "lyrics.progress.done": (
            "Готово.\nНайдено: {found}\nПропущено: {skipped}\nНе найдено: {not_found}"
        ),
        "plural.track.1": "трек",
        "plural.track.2": "трека",
        "plural.track.5": "треков",
    },
    "be": {
        "menu.library": "Бібліятэка",
        "menu.help": "Дапамога",
        "menu.cancel": "Адмена",
        "menu.language": "Мова",
        "cmd.start": "Галоўнае меню",
        "cmd.library": "Бібліятэка",
        "cmd.help": "Дапамога",
        "cmd.cancel": "Адмяніць аперацыю",
        "cmd.language": "Мова інтэрфейсу",
        "lang.pick": "Выбіры мову інтэрфейсу:",
        "lang.changed": "Мова зменена на {language}.",
        "lang.ru": "Русский",
        "lang.be": "Беларуская",
        "lang.en": "English",
        "welcome.body": (
            "Прывітанне! Адправі спасылку на трэк, альбом або плэйліст "
            "з Spotify, SoundCloud або YouTube Music.\n"
            "Або проста прышлі аўдыёфайл.\n\n"
            "Пасля загрузкі можна адрэдагаваць метаданыя "
            "і захаваць файл у бібліятэку.\n\n"
            "Карыстайся кнопкамі меню ўнізе або камандамі:\n"
            "/library — бібліятэка\n"
            "/help — дапамога\n"
            "/cancel — адмяніць аперацыю"
        ),
        "welcome.library_count": "\n\nУ бібліятэцы: {count} {tracks}.",
        "welcome.quick_access": "Хуткі доступ:",
        "help.body": (
            "Як карыстацца:\n\n"
            "1. Адправі спасылку Spotify, SoundCloud або YouTube Music\n"
            "   — або прышлі аўдыёфайл напрамую\n"
            "2. Дачакайся загрузкі\n"
            "3. Адрэдагуй метаданыя кнопкамі\n"
            "4. Націсні «Ужыць» для захавання\n\n"
            "Бібліятэка:\n"
            "• Кнопка «Бібліятэка» або /library\n\n"
            "Тэксты песень:\n"
            "• «Дадаць тэкст» — пошук на Genius\n"
            "• «Уставіць тэкст» — уручную\n"
            "• «Свой запыт» — іншы запыт да Genius\n\n"
            "Кнопка «Адмена» або /cancel — адмяніць аперацыю"
        ),
        "common.session_expired": "Сесія скончылася.",
        "common.session_expired_link": "Сесія скончылася. Адправі спасылку зноў.",
        "common.open_library_again": "Адкрый бібліятэку зноў: /library",
        "common.open_library": "Адкрый бібліятэку: /library",
        "common.cancel": "Адмена",
        "common.ok": "Ок",
        "common.yes": "Так",
        "common.no": "Не",
        "common.yes_delete": "Так, выдаліць",
        "common.save": "Захаваць",
        "common.apply": "Ужыць",
        "common.saving": "Захоўваю...",
        "common.loading": "Загружаю...",
        "common.skipped": "Прапушчана",
        "common.error_save": "Памылка пры захаванні.",
        "common.track_not_found": "Трэк не знойдзены",
        "common.file_not_found": "Файл не знойдзены",
        "common.no_active_track": "Няма актыўнага трэка.",
        "common.operation_cancelled": "Аперацыя адменена.",
        "link.unknown": (
            "Не распазнаў спасылку. Адправі Spotify / SoundCloud / "
            "YouTube Music або аўдыёфайл."
        ),
        "file.busy": "Зараз ідзе іншая аперацыя. Завершы яе або націсні «Адмена» ў меню.",
        "dl.conflict": (
            "Зараз ідзе іншая аперацыя.\n"
            "Замяніць бягучую?"
        ),
        "dl.replace": "Замяніць",
        "dl.link_not_found": "Спасылка не знойдзена",
        "dl.link_invalid": "Некарэктная спасылка",
        "dl.replacing": "Замяняю бягучую аперацыю...",
        "dl.link_cancelled": "Новая спасылка адменена.",
        "dl.downloading": "Загрузка {current}/{total}: {title}",
        "dl.downloaded": "Загружана: {count} {tracks} ({label})",
        "dl.download_error": "Памылка: {error}",
        "dl.download_failed": "Не ўдалося спампаваць трэкі.",
        "dl.unexpected_error": "Нечаканая памылка пры загрузцы.",
        "dl.partial": (
            "Загружана {downloaded}/{total} {tracks}.\n\n"
            "Не ўдалося спампаваць:\n{failed_list}"
        ),
        "dl.all_failed": "Не ўдалося спампаваць ніводнага трэка.\n\n{failed_list}",
        "dl.retry_failed": "🔄 Паўтарыць",
        "dl.skip_failed": "⏭ Прапусціць",
        "dl.retrying": "Паўтор {current}/{total}: {title}",
        "dl.save_failed_prompt": "Захаваць {count} невядачых трэкаў у файл?",
        "dl.save_failed_yes": "Так, захаваць",
        "dl.save_failed_no": "Не",
        "dl.save_failed_done": "Невядачныя трэкі захаваны ў failed_tracks.json",
        "dl.getting_audio": "Атрымліваю аўдыёфайл...",
        "dl.getting_file": "Атрымліваю файл...",
        "dl.type.track": "трэк",
        "dl.type.album": "альбом",
        "dl.type.playlist": "плэйліст",
        "dl.type.file": "файл",
        "library.title": "📚 Бібліятэка ({count} {tracks})",
        "library.search_active": "\nПошук: «{query}»",
        "library.page": "Старонка {current}/{total}",
        "library.select": "Выбіры трэк для рэдагавання:",
        "library.empty": "Бібліятэка пустая. Спачатку спампуй трэкі па спасылцы.",
        "library.closed": "Бібліятэка закрыта.",
        "library.search_prompt": "Увядзі назву, выканаўцу або альбом для пошуку:",
        "library.search_none": "Па запыце «{query}» нічога не знойдзена.",
        "library.search_invalid": "Адправі тэкставы запыт для пошуку.",
        "library.refreshed": "Абноўлена",
        "library.search_cleared": "Пошук скінуты",
        "library.file_removed": "Файл выдалены. Абнаві спіс.",
        "library.editing": "Рэдагаванне:\n`{path}`",
        "library.search": "Пошук",
        "library.reset": "Скінуць",
        "library.refresh": "Абнавіць",
        "library.close": "Закрыць",
        "library.to_library": "Да бібліятэкі",
        "meta.field.title": "Назва",
        "meta.field.artist": "Выканаўца",
        "meta.field.album": "Альбом",
        "meta.field.genre": "Жанр",
        "meta.field.year": "Год",
        "meta.field.cover": "Вокладка",
        "meta.field.track_number": "№ трэка",
        "meta.card.track_number": "🔢 Трэк #: {value}",
        "meta.invalid_track_number": "Увядзі цэлае лік ад 1 і вышэй.",
        "meta.track_number_common_hint": "Нумар трэка рэдагуецца ў рэжыме «Па трэках».",
        "meta.card.edit_header": "✏️ Рэдагаванне захаванага трэка\n\n",
        "meta.card.track_header": "Трэк {current}/{total}\n\n",
        "meta.card.album_header": "Альбом ({count} трэкаў) — агульныя тэгі\n\n",
        "meta.card.no_data": "Няма даных пра трэк.",
        "meta.card.title": "🎵 Назва: {value}",
        "meta.card.artist": "👤 Выканаўца: {value}",
        "meta.card.album": "💿 Альбом: {value}",
        "meta.card.genre": "🏷 Жанр: {value}",
        "meta.card.year": "📅 Год: {value}",
        "meta.card.cover": "🖼 Вокладка: {value}",
        "meta.card.lyrics": "📝 Тэкст: {value}",
        "meta.yes": "ёсць",
        "meta.no": "няма",
        "meta.dash": "—",
        "meta.lyrics.add": "Дадаць тэкст",
        "meta.lyrics.update": "Абнавіць тэкст",
        "meta.lyrics.paste": "Уставіць тэкст",
        "meta.lyrics.status_none": "няма",
        "meta.lyrics.status_count": "ёсць у {count}/{total} трэкаў",
        "meta.lyrics.status_chars": "ёсць ({count} сімв.)",
        "meta.mode.per_track": "Па трэках",
        "meta.mode.common": "Агульныя тэгі",
        "meta.mode.label": "Рэжым: {mode}",
        "meta.mode.per_track_alert": "Рэжым: па трэках",
        "meta.mode.common_alert": "Рэжым: агульныя тэгі",
        "meta.play": "Слухаць",
        "meta.delete": "Выдаліць",
        "meta.sending": "Адпраўляю...",
        "meta.delete_prompt": (
            "Выдаліць трэк «{label}»?\n"
            "Файл будзе выдалены з дыска без магчымасці аднаўлення."
        ),
        "meta.delete_failed": "Не ўдалося выдаліць файл.",
        "meta.deleted": "Выдалена:\n`{path}`",
        "meta.delete_cancelled": "Выдаленне адменена.",
        "meta.deleted_alert": "Выдалена",
        "meta.library_empty": "Бібліятэка пустая.",
        "meta.saved_file": "Захавана ў файл.",
        "meta.updated_apply": "Абноўлена. Націсні «Ужыць» для захавання ў файл.",
        "meta.lyrics_saved_file": "Тэкст захаваны ў файл.",
        "meta.lyrics_added_apply": "Тэкст дададзены. Націсні «Ужыць» для захавання ў файл.",
        "meta.paste_album_hint": (
            "Для альбома пераключыся ў рэжым «Па трэках», "
            "каб уставіць тэкст канкрэтнаму трэку."
        ),
        "meta.paste_prompt": (
            "Прышлі тэкст песні для «{title}» адным паведамленнем\n"
            "ці адправі .txt файл."
        ),
        "meta.paste_invalid": "Прышлі тэкст паведамленнем або .txt файл.",
        "meta.paste_empty_file": "Файл пусты. Прышлі тэкст са змесцівам.",
        "meta.paste_invalid_type": "Прышлі тэкст песні паведамленнем або .txt файлам.",
        "meta.paste_empty": "Тэкст не можа быць пустым.",
        "meta.paste_error": "Памылка пры захаванні тэксту.",
        "meta.cover_prompt": "Прышлі выяву вокладкі (як фота).",
        "meta.field_prompt": "Увядзі новае значэнне для поля «{field}»:",
        "meta.cover_saved": "Вокладка захавана ў файл.",
        "meta.cover_updated": "Вокладка абноўлена. Націсні «Ужыць» для захавання ў файл.",
        "meta.cover_invalid": "Прышлі вокладку як фота (не файл і не тэкст).",
        "meta.edit_cancelled": "Рэдагаванне адменена.",
        "meta.saved_path": "Захавана:\n`{path}`",
        "meta.saved_many": "Захавана {count} трэкаў:\n{lines}{extra}",
        "meta.saved_extra": "\n... і яшчэ {count} файлаў",
        "lyrics.custom_hint": (
            "Увядзі запыт для Genius, напрыклад:\n"
            "Психопатия Miyagi Andy Padna"
        ),
        "lyrics.overwrite_prompt": "У некаторых трэкаў ужо ёсць тэкст. Што зрабіць?",
        "lyrics.replace_prompt": "У трэка ўжо ёсць тэкст. Замяніць?",
        "lyrics.only_empty": "Толькі пустыя",
        "lyrics.replace_all": "Замяніць усе",
        "lyrics.replace": "Замяніць",
        "lyrics.cancelled": "Даданне тэксту адменена.",
        "lyrics.backlog.prompt_on_apply": "Захавана. {count} трэкаў без тэксту. Дадаць у чаргу?",
        "lyrics.backlog.scan_prompt": "У бібліятэцы {count} трэкаў без тэксту. Дадаць у чаргу?",
        "lyrics.backlog.added": "Дададзена {count} трэкаў у lyrics_backlog.json",
        "lyrics.backlog.none": "Усе трэкі ўжо з тэкстамі або ўжо ў чарзе.",
        "lyrics.backlog.yes": "Так, дадаць",
        "lyrics.backlog.no": "Не",
        "library.lyrics_queue": "Трэкі без тэксту",
        "cmd.lyrics_queue": "Чарга без тэкstаў",
        "lyrics.search_expired": "Сесія пошуку скончылася. Пачні зноў.",
        "lyrics.query_empty": "Запыт не можа быць пустым.",
        "lyrics.searching_query": "Шукаю па запыце: {query}...",
        "lyrics.searching": "Шукаю тэкст: {title}...",
        "lyrics.not_found_query": "Нічога не знойдзена. Паспрабуй іншы запыт.",
        "lyrics.query_invalid": "Адправі тэкставы запыт для пошуку на Genius.",
        "lyrics.candidate_missing": "Варыянт не знойдзены",
        "lyrics.loading": "Загружаю тэкст...",
        "lyrics.error": "Памылка: {error}",
        "lyrics.save_error": "Памылка захавання: {error}",
        "lyrics.pick_header": "Выбіры варыянт для «{title}»:\nЛепшае супадзенне: {score}%",
        "lyrics.pick_title": "Варыянты з Genius:",
        "lyrics.not_found": "Тэкст не знойдзены на Genius: {title}",
        "lyrics.try_custom": "Паспрабуй свой запыт:",
        "lyrics.custom_query": "Свой запыт",
        "lyrics.skip": "Прапусціць",
        "lyrics.mode_empty": "Рэжым: толькі пустыя",
        "lyrics.mode_all": "Рэжым: замяніць усе",
        "lyrics.confirm_mode_prompt": "Як дадаваць тэксты?",
        "lyrics.auto_mode": "Аўта — без пацверджання",
        "lyrics.interactive_mode": "З пацверджаннем",
        "lyrics.auto_mode_selected": "Рэжым: аўта — без пацверджання",
        "lyrics.interactive_mode_selected": "Рэжым: з пацверджаннем",
        "lyrics.manual_remaining": (
            "Не атрымалася дадаць тэкст для:\n{titles}\n\n"
            "Апрацуй гэтыя трэкі ўручную — пераключыся ў рэжым «па трэках» "
            "або дадай тэкст для кожнага асобна."
        ),
        "lyrics.progress.header": "Тэксты песень: {done}/{total}",
        "lyrics.progress.stats": (
            "Знойдзена: {found} | Прапушчана: {skipped} | Не знойдзена: {not_found}"
        ),
        "lyrics.progress.now": "Зараз: {title}",
        "lyrics.progress.searching": "Шукаю на Genius...",
        "lyrics.progress.skipped_has": "Прапушчана (ужо ёсць тэкст): {title}",
        "lyrics.progress.error": "Памылка: {error}",
        "lyrics.progress.not_found": "Не знойдзена: {title}",
        "lyrics.progress.low_score": "Прапушчана (нізкае супадзенне {score}%): {title}",
        "lyrics.progress.added": "Дададзена: {title} ({score}%)",
        "lyrics.progress.awaiting": "Чакае выбару: {title}",
        "lyrics.progress.done": (
            "Гатова.\nЗнойдзена: {found}\nПрапушчана: {skipped}\nНе знойдзена: {not_found}"
        ),
        "plural.track.1": "трэк",
        "plural.track.2": "трэкі",
        "plural.track.5": "трэкаў",
    },
    "en": {
        "menu.library": "Library",
        "menu.help": "Help",
        "menu.cancel": "Cancel",
        "menu.language": "Language",
        "cmd.start": "Main menu",
        "cmd.library": "Library",
        "cmd.help": "Help",
        "cmd.cancel": "Cancel operation",
        "cmd.language": "Interface language",
        "lang.pick": "Choose interface language:",
        "lang.changed": "Language changed to {language}.",
        "lang.ru": "Русский",
        "lang.be": "Беларуская",
        "lang.en": "English",
        "welcome.body": (
            "Hi! Send a link to a track, album, or playlist "
            "from Spotify, SoundCloud, or YouTube Music.\n"
            "Or send an audio file directly.\n\n"
            "After download you can edit metadata "
            "and save the file to your library.\n\n"
            "Use the menu buttons below or commands:\n"
            "/library — library\n"
            "/help — help\n"
            "/cancel — cancel operation"
        ),
        "welcome.library_count": "\n\nIn library: {count} {tracks}.",
        "welcome.quick_access": "Quick access:",
        "help.body": (
            "How to use:\n\n"
            "1. Send a Spotify, SoundCloud, or YouTube Music link\n"
            "   — or send an audio file directly\n"
            "2. Wait for the download\n"
            "3. Edit metadata with the buttons\n"
            "4. Press «Apply» to save\n\n"
            "Library:\n"
            "• «Library» button or /library\n\n"
            "Lyrics:\n"
            "• «Add lyrics» — search on Genius\n"
            "• «Paste lyrics» — manually\n"
            "• «Custom query» — different Genius search\n\n"
            "«Cancel» button or /cancel — cancel the current operation"
        ),
        "common.session_expired": "Session expired.",
        "common.session_expired_link": "Session expired. Send a link again.",
        "common.open_library_again": "Open library again: /library",
        "common.open_library": "Open library: /library",
        "common.cancel": "Cancel",
        "common.ok": "OK",
        "common.yes": "Yes",
        "common.no": "No",
        "common.yes_delete": "Yes, delete",
        "common.save": "Save",
        "common.apply": "Apply",
        "common.saving": "Saving...",
        "common.loading": "Loading...",
        "common.skipped": "Skipped",
        "common.error_save": "Failed to save.",
        "common.track_not_found": "Track not found",
        "common.file_not_found": "File not found",
        "common.no_active_track": "No active track.",
        "common.operation_cancelled": "Operation cancelled.",
        "link.unknown": (
            "Unrecognized link. Send Spotify / SoundCloud / "
            "YouTube Music or an audio file."
        ),
        "file.busy": "Another operation is in progress. Finish it or press «Cancel».",
        "dl.conflict": (
            "Another operation is in progress.\n"
            "Replace current?"
        ),
        "dl.replace": "Replace",
        "dl.link_not_found": "Link not found",
        "dl.link_invalid": "Invalid link",
        "dl.replacing": "Replacing current operation...",
        "dl.link_cancelled": "New link cancelled.",
        "dl.downloading": "Downloading {current}/{total}: {title}",
        "dl.downloaded": "Downloaded: {count} {tracks} ({label})",
        "dl.download_error": "Error: {error}",
        "dl.download_failed": "Failed to download tracks.",
        "dl.unexpected_error": "Unexpected error during download.",
        "dl.partial": (
            "Downloaded {downloaded}/{total} {tracks}.\n\n"
            "Failed to download:\n{failed_list}"
        ),
        "dl.all_failed": "Failed to download any tracks.\n\n{failed_list}",
        "dl.retry_failed": "🔄 Retry",
        "dl.skip_failed": "⏭ Skip",
        "dl.retrying": "Retry {current}/{total}: {title}",
        "dl.save_failed_prompt": "Save {count} failed tracks to file?",
        "dl.save_failed_yes": "Yes, save",
        "dl.save_failed_no": "No",
        "dl.save_failed_done": "Failed tracks saved to failed_tracks.json",
        "dl.getting_audio": "Receiving audio file...",
        "dl.getting_file": "Receiving file...",
        "dl.type.track": "track",
        "dl.type.album": "album",
        "dl.type.playlist": "playlist",
        "dl.type.file": "file",
        "library.title": "📚 Library ({count} {tracks})",
        "library.search_active": "\nSearch: «{query}»",
        "library.page": "Page {current}/{total}",
        "library.select": "Choose a track to edit:",
        "library.empty": "Library is empty. Download tracks first.",
        "library.closed": "Library closed.",
        "library.search_prompt": "Enter title, artist, or album to search:",
        "library.search_none": "Nothing found for «{query}».",
        "library.search_invalid": "Send a text search query.",
        "library.refreshed": "Updated",
        "library.search_cleared": "Search cleared",
        "library.file_removed": "File deleted. Refresh the list.",
        "library.editing": "Editing:\n`{path}`",
        "library.search": "Search",
        "library.reset": "Reset",
        "library.refresh": "Refresh",
        "library.close": "Close",
        "library.to_library": "To library",
        "meta.field.title": "Title",
        "meta.field.artist": "Artist",
        "meta.field.album": "Album",
        "meta.field.genre": "Genre",
        "meta.field.year": "Year",
        "meta.field.cover": "Cover",
        "meta.field.track_number": "Track #",
        "meta.card.track_number": "🔢 Track #: {value}",
        "meta.invalid_track_number": "Enter a whole number of 1 or greater.",
        "meta.track_number_common_hint": "Track number is edited in per-track mode.",
        "meta.card.edit_header": "✏️ Editing saved track\n\n",
        "meta.card.track_header": "Track {current}/{total}\n\n",
        "meta.card.album_header": "Album ({count} tracks) — common tags\n\n",
        "meta.card.no_data": "No track data.",
        "meta.card.title": "🎵 Title: {value}",
        "meta.card.artist": "👤 Artist: {value}",
        "meta.card.album": "💿 Album: {value}",
        "meta.card.genre": "🏷 Genre: {value}",
        "meta.card.year": "📅 Year: {value}",
        "meta.card.cover": "🖼 Cover: {value}",
        "meta.card.lyrics": "📝 Lyrics: {value}",
        "meta.yes": "yes",
        "meta.no": "no",
        "meta.dash": "—",
        "meta.lyrics.add": "Add lyrics",
        "meta.lyrics.update": "Update lyrics",
        "meta.lyrics.paste": "Paste lyrics",
        "meta.lyrics.status_none": "none",
        "meta.lyrics.status_count": "in {count}/{total} tracks",
        "meta.lyrics.status_chars": "yes ({count} chars)",
        "meta.mode.per_track": "Per track",
        "meta.mode.common": "Common tags",
        "meta.mode.label": "Mode: {mode}",
        "meta.mode.per_track_alert": "Mode: per track",
        "meta.mode.common_alert": "Mode: common tags",
        "meta.play": "Listen",
        "meta.delete": "Delete",
        "meta.sending": "Sending...",
        "meta.delete_prompt": (
            "Delete track «{label}»?\n"
            "The file will be permanently deleted from disk."
        ),
        "meta.delete_failed": "Failed to delete file.",
        "meta.deleted": "Deleted:\n`{path}`",
        "meta.delete_cancelled": "Deletion cancelled.",
        "meta.deleted_alert": "Deleted",
        "meta.library_empty": "Library is empty.",
        "meta.saved_file": "Saved to file.",
        "meta.updated_apply": "Updated. Press «Apply» to save to file.",
        "meta.lyrics_saved_file": "Lyrics saved to file.",
        "meta.lyrics_added_apply": "Lyrics added. Press «Apply» to save to file.",
        "meta.paste_album_hint": (
            "For albums switch to «Per track» mode "
            "to paste lyrics for a specific track."
        ),
        "meta.paste_prompt": (
            "Send lyrics for «{title}» in one message\n"
            "or upload a .txt file."
        ),
        "meta.paste_invalid": "Send text or a .txt file.",
        "meta.paste_empty_file": "File is empty. Send text with content.",
        "meta.paste_invalid_type": "Send lyrics as text or a .txt file.",
        "meta.paste_empty": "Lyrics cannot be empty.",
        "meta.paste_error": "Failed to save lyrics.",
        "meta.cover_prompt": "Send cover image (as photo).",
        "meta.field_prompt": "Enter new value for «{field}»:",
        "meta.cover_saved": "Cover saved to file.",
        "meta.cover_updated": "Cover updated. Press «Apply» to save to file.",
        "meta.cover_invalid": "Send cover as photo (not file or text).",
        "meta.edit_cancelled": "Editing cancelled.",
        "meta.saved_path": "Saved:\n`{path}`",
        "meta.saved_many": "Saved {count} tracks:\n{lines}{extra}",
        "meta.saved_extra": "\n... and {count} more files",
        "lyrics.custom_hint": (
            "Enter Genius query, for example:\n"
            "Psihopatiya Miyagi Andy Padna"
        ),
        "lyrics.overwrite_prompt": "Some tracks already have lyrics. What to do?",
        "lyrics.replace_prompt": "Track already has lyrics. Replace?",
        "lyrics.only_empty": "Empty only",
        "lyrics.replace_all": "Replace all",
        "lyrics.replace": "Replace",
        "lyrics.cancelled": "Lyrics addition cancelled.",
        "lyrics.backlog.prompt_on_apply": "Saved. {count} tracks without lyrics. Add to queue?",
        "lyrics.backlog.scan_prompt": "Found {count} tracks without lyrics in library. Add to queue?",
        "lyrics.backlog.added": "Added {count} tracks to lyrics_backlog.json",
        "lyrics.backlog.none": "All tracks already have lyrics or are already queued.",
        "lyrics.backlog.yes": "Yes, add",
        "lyrics.backlog.no": "No",
        "library.lyrics_queue": "Tracks without lyrics",
        "cmd.lyrics_queue": "Lyrics queue",
        "lyrics.search_expired": "Search session expired. Start again.",
        "lyrics.query_empty": "Query cannot be empty.",
        "lyrics.searching_query": "Searching: {query}...",
        "lyrics.searching": "Searching lyrics: {title}...",
        "lyrics.not_found_query": "Nothing found. Try another query.",
        "lyrics.query_invalid": "Send a text query to search on Genius.",
        "lyrics.candidate_missing": "Option not found",
        "lyrics.loading": "Loading lyrics...",
        "lyrics.error": "Error: {error}",
        "lyrics.save_error": "Save error: {error}",
        "lyrics.pick_header": "Choose option for «{title}»:\nBest match: {score}%",
        "lyrics.pick_title": "Genius options:",
        "lyrics.not_found": "Lyrics not found on Genius: {title}",
        "lyrics.try_custom": "Try custom query:",
        "lyrics.custom_query": "Custom query",
        "lyrics.skip": "Skip",
        "lyrics.mode_empty": "Mode: empty only",
        "lyrics.mode_all": "Mode: replace all",
        "lyrics.confirm_mode_prompt": "How to add lyrics?",
        "lyrics.auto_mode": "Auto — no confirmation",
        "lyrics.interactive_mode": "With confirmation",
        "lyrics.auto_mode_selected": "Mode: auto — no confirmation",
        "lyrics.interactive_mode_selected": "Mode: with confirmation",
        "lyrics.manual_remaining": (
            "Could not add lyrics for:\n{titles}\n\n"
            "Handle these tracks manually — switch to per-track mode "
            "or add lyrics for each one separately."
        ),
        "lyrics.progress.header": "Lyrics: {done}/{total}",
        "lyrics.progress.stats": (
            "Found: {found} | Skipped: {skipped} | Not found: {not_found}"
        ),
        "lyrics.progress.now": "Now: {title}",
        "lyrics.progress.searching": "Searching Genius...",
        "lyrics.progress.skipped_has": "Skipped (already has lyrics): {title}",
        "lyrics.progress.error": "Error: {error}",
        "lyrics.progress.not_found": "Not found: {title}",
        "lyrics.progress.low_score": "Skipped (low match {score}%): {title}",
        "lyrics.progress.added": "Added: {title} ({score}%)",
        "lyrics.progress.awaiting": "Awaiting choice: {title}",
        "lyrics.progress.done": (
            "Done.\nFound: {found}\nSkipped: {skipped}\nNot found: {not_found}"
        ),
        "plural.track.1": "track",
        "plural.track.2": "tracks",
        "plural.track.5": "tracks",
    },
}


def get_lang(user_id: int | None) -> str:
    if user_id is None:
        return DEFAULT_LANG
    return language_store.get_or_default(user_id)


def has_lang(user_id: int) -> bool:
    return language_store.get(user_id) is not None


def set_lang(user_id: int, lang: str) -> None:
    language_store.set(user_id, lang)


def t(user_id: int | None, key: str, /, **kwargs: str | int) -> str:
    lang = get_lang(user_id)
    catalog = MESSAGES.get(lang) or MESSAGES[DEFAULT_LANG]
    template = catalog.get(key) or MESSAGES[DEFAULT_LANG][key]
    if kwargs:
        return template.format(**kwargs)
    return template


def plural(user_id: int | None, kind: str, count: int) -> str:
    lang = get_lang(user_id)
    if lang == "en":
        return "track" if count == 1 else "tracks"

    n = abs(count) % 100
    n1 = n % 10
    if n1 == 1 and n != 11:
        suffix = "1"
    elif 2 <= n1 <= 4 and not (12 <= n <= 14):
        suffix = "2"
    else:
        suffix = "5"
    return MESSAGES[lang][f"plural.{kind}.{suffix}"]


def all_menu_texts() -> frozenset[str]:
    texts: set[str] = set()
    for lang in SUPPORTED_LANGS:
        for action in ("library", "help", "cancel", "language"):
            texts.add(MESSAGES[lang][f"menu.{action}"])
    return frozenset(texts)


def resolve_menu_action(text: str) -> str | None:
    for lang in SUPPORTED_LANGS:
        for action in ("library", "help", "cancel", "language"):
            if text == MESSAGES[lang][f"menu.{action}"]:
                return action
    return None


def field_label(user_id: int | None, field: str) -> str:
    return t(user_id, f"meta.field.{field}")
