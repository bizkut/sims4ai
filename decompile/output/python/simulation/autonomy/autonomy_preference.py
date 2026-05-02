# Decompiled with unpyc3
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableTuple, TunableEnumEntry, OptionalTunable, Tunable
import enum

class AutonomyPreferenceType(enum.Int):
    ALLOWED = 0
    DISALLOWED = 1
    USE_PREFERENCE = 2
    USE_ONLY = 3

class ObjectPreferenceTag(DynamicEnum):
    INVALID = -1

class TunableAutonomyPreference(TunableTuple):

    def __init__(self, is_scoring, use_only=False, **kwargs):
        super().__init__(tag=TunableEnumEntry(description="""
                The preference tag associated with this interaction's 
                ownership settings.
                """, tunable_type=ObjectPreferenceTag, default=ObjectPreferenceTag.INVALID, invalid_enums=(ObjectPreferenceTag.INVALID,)), should_set=OptionalTunable(description="""
                Whether or not running this interaction sets an autonomy
                preference for the target object.
                """, tunable=TunableTuple(autonomous=Tunable(description="""
                        Whether or not this should be set when this interaction 
                        is running autonomously.
                        """, tunable_type=bool, default=False), should_force=Tunable(description="""
                        If True, override any existing preference.
                        If False, leave existing preference as is.
                        """, tunable_type=bool, default=False)), enabled_by_default=True, disabled_value=False, disabled_name='false', enabled_name='true'), should_clear=Tunable(description="""
                If True, clears the preference for this object.
                If False, sets the preference for this object
                """, tunable_type=bool, default=False), locked_args={'is_scoring': is_scoring, 'use_only': use_only}, **kwargs)

