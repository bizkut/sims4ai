# Decompiled with unpyc3
from sims4.tuning.tunable import TunableEnumEntry
import enum
import tag

class GalleryGameplayTuning:
    EXPORT_SAVE_DATA_TO_GALLERY_TAG = TunableEnumEntry(description="""
        Reference to the tag used for marking objects that require their 
        save data to be stored in the gallery.
        i.e. Craftables, books, etc.
        """, tunable_type=tag.Tag, default=tag.Tag.INVALID)

class ContentSource(enum.Int, export=False):
    DEFAULT = 0
    LIBRARY = 1
    GALLERY = 2
    HOUSEHOLD_INVENTORY_PROXY = 3

