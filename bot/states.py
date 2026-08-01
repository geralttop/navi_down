from aiogram.fsm.state import State, StatesGroup


class MetadataStates(StatesGroup):
    editing_field = State()
    waiting_cover = State()
    waiting_manual_lyrics = State()


class LyricsStates(StatesGroup):
    waiting_custom_query = State()


class LibraryStates(StatesGroup):
    waiting_search_query = State()
