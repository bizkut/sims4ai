# Decompiled with unpyc3
from sims4.localization import TunableLocalizedString, LocalizationHelperTuning, TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableTuple
import sims4.reload
import tag
with sims4.reload.protected(globals()):
    ALL_GENRE_SET = None

class Genre:
    TAG_TO_TUNING_MAP = TunableMapping(description="""
        Mapping between genres and their tuning. All tags added to this mapping
        are automatically considered a genre tag.
        """, key_type=TunableEnumEntry(description="""
            Tag of the genre.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), value_type=TunableTuple(description="""
            Tuning for the genre.
            """, localized_name=TunableLocalizedString(description="""
                The name of the genre.
                """)))
    GENRE_PREFIX_STRING_FACTORY = TunableLocalizedStringFactory(description="""
        The prefix that will be displayed. {0.String} will be the comma-
        separated list of genres the object has.
        """)

    @staticmethod
    def get_genres(obj):
        global ALL_GENRE_SET
        if ALL_GENRE_SET is None:
            ALL_GENRE_SET = frozenset(Genre.TAG_TO_TUNING_MAP.keys())
        object_tags = set(obj.get_tags())
        return ALL_GENRE_SET & object_tags

    @staticmethod
    def get_genre_localized_string(obj):
        genres = Genre.get_genres(obj)
        if not genres:
            return
        strings = tuple(Genre.TAG_TO_TUNING_MAP[genre].localized_name for genre in genres)
        comma_seperated_list = LocalizationHelperTuning.get_comma_separated_list(*strings)
        genre_text = Genre.GENRE_PREFIX_STRING_FACTORY(comma_seperated_list)
        return genre_text

