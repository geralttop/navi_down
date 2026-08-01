from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.i18n import field_label, t


def metadata_keyboard(
    user_id: int,
    *,
    album_mode: bool = False,
    per_track_mode: bool = False,
    current_index: int = 0,
    total_tracks: int = 1,
    edit_mode: bool = False,
    lyrics_button: str | None = None,
) -> InlineKeyboardMarkup:
    if lyrics_button is None:
        lyrics_button = t(user_id, "meta.lyrics.add")

    show_track_number = edit_mode or not album_mode or per_track_mode

    row1 = [
        InlineKeyboardButton(text=field_label(user_id, "artist"), callback_data="meta:artist"),
        InlineKeyboardButton(text=field_label(user_id, "title"), callback_data="meta:title"),
        InlineKeyboardButton(text=field_label(user_id, "album"), callback_data="meta:album"),
    ]
    row2 = [
        InlineKeyboardButton(text=field_label(user_id, "genre"), callback_data="meta:genre"),
        InlineKeyboardButton(text=field_label(user_id, "year"), callback_data="meta:year"),
        InlineKeyboardButton(text=field_label(user_id, "cover"), callback_data="meta:cover"),
    ]
    rows: list[list[InlineKeyboardButton]] = [row1, row2]
    if show_track_number:
        rows.append([
            InlineKeyboardButton(
                text=field_label(user_id, "track_number"),
                callback_data="meta:track_number",
            ),
        ])

    if album_mode and total_tracks > 1:
        mode_label = (
            t(user_id, "meta.mode.per_track")
            if not per_track_mode
            else t(user_id, "meta.mode.common")
        )
        rows.append([
            InlineKeyboardButton(
                text=t(user_id, "meta.mode.label", mode=mode_label),
                callback_data="meta:toggle_mode",
            ),
        ])

        if per_track_mode:
            prev_index = (current_index - 1) % total_tracks
            next_index = (current_index + 1) % total_tracks
            rows.append([
                InlineKeyboardButton(text="◀", callback_data=f"meta:nav:{prev_index}"),
                InlineKeyboardButton(
                    text=f"{current_index + 1}/{total_tracks}",
                    callback_data="meta:noop",
                ),
                InlineKeyboardButton(text="▶", callback_data=f"meta:nav:{next_index}"),
            ])

    rows.append([
        InlineKeyboardButton(text=lyrics_button, callback_data="meta:lyrics"),
        InlineKeyboardButton(text=t(user_id, "meta.lyrics.paste"), callback_data="meta:lyrics:paste"),
    ])

    if edit_mode:
        rows.append([
            InlineKeyboardButton(text=t(user_id, "meta.play"), callback_data="meta:play"),
            InlineKeyboardButton(text=t(user_id, "meta.delete"), callback_data="meta:delete"),
        ])

    rows.append([
        InlineKeyboardButton(
            text=t(user_id, "common.save") if edit_mode else t(user_id, "common.apply"),
            callback_data="meta:apply",
        ),
        InlineKeyboardButton(text=t(user_id, "common.cancel"), callback_data="meta:cancel"),
    ])

    if edit_mode:
        rows.insert(-1, [
            InlineKeyboardButton(text=t(user_id, "library.to_library"), callback_data="lib:back"),
        ])

    return InlineKeyboardMarkup(inline_keyboard=rows)


def delete_confirm_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(user_id, "common.yes_delete"),
                    callback_data="meta:delete:yes",
                ),
                InlineKeyboardButton(text=t(user_id, "common.no"), callback_data="meta:delete:no"),
            ],
        ]
    )
