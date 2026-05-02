# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from custom_schedules.custom_schedule import CustomSchedule
    from date_and_time import DateAndTime
    from situations.situation import Situation
    from situations.situation_guest_list import SituationGuestInfo
    from situations.situation_job import SituationJob
    from situations.situation_serialization import SituationSeed
    from typing import List, Iterator, Optional, Set, Tuple
from tag import Tag

class SituationEditable:

    def is_situation_editable(self) -> 'bool':
        return True

    def is_situation_running(self) -> 'bool':
        return False

    def get_source_uid(self) -> 'int':
        raise NotImplementedError

    def get_situation_type(self) -> 'Situation':
        raise NotImplementedError

    def get_situation_zone_id(self) -> 'int':
        raise NotImplementedError

    def get_creation_time(self) -> 'DateAndTime':
        raise NotImplementedError

    def get_job_type_to_guest_infos(self) -> 'Iterator[SituationJob, List[SituationGuestInfo]]':
        raise NotImplementedError

    def get_special_object(self) -> 'Tuple[Optional[int], Optional[str]]':
        return (None, None)

    def get_situation_activity_ids(self) -> 'Set[int]':
        return set()

    def get_guest_attire_color(self) -> 'Tag':
        return Tag.INVALID

    def get_guest_attire_style(self) -> 'Tag':
        return Tag.INVALID

    def get_apply_appearance_modifier(self) -> 'bool':
        return False

    def get_situation_duration_nights(self) -> 'Optional[int]':
        pass

    def get_getaway_schedule(self) -> 'Optional[CustomSchedule]':
        pass

    def get_recurring_days(self) -> 'Tuple[int, ...]':
        return ()

    def get_end_time(self) -> 'Optional[DateAndTime]':
        pass

class SituationEditableSeedWrapper(SituationEditable):

    def __init__(self, source_uid:'int', situation_seed:'SituationSeed', creation_time:'DateAndTime'):
        self._source_uid = source_uid
        self._situation_seed = situation_seed
        self._creation_time = creation_time

    def get_situation_seed(self) -> 'SituationSeed':
        return self._situation_seed

    def is_situation_editable(self) -> 'bool':
        return self._situation_seed is not None

    def get_source_uid(self) -> 'int':
        return self._source_uid

    def get_situation_type(self) -> 'Situation':
        return self._situation_seed.situation_type

    def get_job_type_to_guest_infos(self) -> 'Iterator[SituationJob, List[SituationGuestInfo]]':
        return self._situation_seed.guest_list.job_type_to_guest_infos.items()

    def get_situation_zone_id(self) -> 'int':
        return self._situation_seed.zone_id

    def get_creation_time(self) -> 'DateAndTime':
        return self._creation_time

    def get_special_object(self) -> 'Tuple[Optional[int], Optional[str]]':
        return (self._situation_seed.special_object_definition_id, self._situation_seed.special_object_name)

    def get_situation_activity_ids(self) -> 'Set[int]':
        if self._situation_seed.situation_activity_ids:
            return self._situation_seed.situation_activity_ids
        return set()

    def get_guest_attire_color(self) -> 'Tag':
        if self._situation_seed.guest_attire_color:
            return self._situation_seed.guest_attire_color
        return Tag.INVALID

    def get_guest_attire_style(self) -> 'Tag':
        if self._situation_seed.guest_attire_style:
            return self._situation_seed.guest_attire_style
        return Tag.INVALID

    def get_apply_appearance_modifier(self) -> 'bool':
        return self._situation_seed.apply_appearance_modifier

