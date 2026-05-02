# Decompiled with unpyc3
import enum
from sims4.tuning.dynamic_enum import DynamicEnum

class DecreeType(DynamicEnum):
    NONE = 0

class TaxLevel(DynamicEnum):
    NONE = 0

class KingdomTitlePriority(enum.Int, export=False):
    PRIMARY_SECONDARY = 0
    TERTIARY = 1

class KingdomPriority(enum.Int, export=False):
    PRIMARY = 1
    SECONDARY = 2
    TERTIARY = 3

class KingdomRemoveCareerMode(enum.Int, export=False):
    REMOVE = 0
    LAY_OFF = 1

class KingdomPronounsGender(enum.Int, export=False):
    MALE = 0
    FEMALE = 1
    NEUTRAL = 2

class KingdomCareerInheritanceReason(enum.Int, export=False):
    PROMISED = 1
    NOT_PROMISED = 2

