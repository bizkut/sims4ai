# Decompiled with unpyc3
from sims4.tuning.tunable import TunableEnumWithFilter
from tag import Tag

class FireTuning:
    FLAMMABLE_TAG = TunableEnumWithFilter(description="""
        Define a tag that is automatically added to all objects that are
        flammable.
        """, tunable_type=Tag, default=Tag.INVALID, invalid_enums=(Tag.INVALID,), filter_prefixes=('Fire',))

