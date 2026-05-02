# Decompiled with unpyc3
from __future__ import annotations
import itertools
from event_testing.resolver import SingleSimResolver
from objects.game_object import GameObject
from relationships.global_relationship_tuning import RelationshipGlobalTuning
from typing import TYPE_CHECKING
from ui.ui_dialog_notification import UiDialogNotification
if TYPE_CHECKING:
    from default_property_stream_reader import DefaultPropertyStreamReader
    from protocolbuffers.FileSerialization_pb2 import TravelGroupData
    from sims.household import Household
    from sims.sim_info import SimInfo
    from sims4 import PropertyStreamWriter
    from typing import List, Optional, Set, Tuple
from copy import copy
import services
import tag
from autonomy.autonomy_preference import ObjectPreferenceTag
from collections import defaultdict
from objects.object_manager import BED_PREFIX_FILTER
from sims.sim_info_types import Age, SpeciesExtended
from sims4 import log
from sims4.tuning.tunable import TunableList, TunableTuple, TunableEnumSet, TunableSet, TunableEnumWithFilter, TunableEnumEntry, TunableMapping
logger = log.Logger('TravelGroupBedPreferenceMixin', default_owner='cparrish')
SENT_BED_WARNING_TOKEN = 'sent_bed_warning'

class TravelGroupBedPreferenceMixin:

    @staticmethod
    def _bed_assignment_tuning_loaded_callback(*_) -> 'None':
        temp_include_tags = defaultdict(lambda : defaultdict(set))
        temp_exclude_tags = defaultdict(lambda : defaultdict(set))
        for bed_assignment_tuple in TravelGroupBedPreferenceMixin.BED_ASSIGNMENT_DATA:
            for species in bed_assignment_tuple.species:
                for age in bed_assignment_tuple.age:
                    temp_include_tags[species][age].update((bed_assignment_tuple.priority_tags, bed_assignment_tuple.bed_tags))
                    temp_exclude_tags[species][age].update((bed_assignment_tuple.exclude_bed_tags, bed_assignment_tuple.excluded_tags_when_ages_present))
        TravelGroupBedPreferenceMixin.BED_INCLUDE_EXCLUDE_TAGS = {}
        for (species, age_tags_dict) in temp_include_tags.items():
            age_tag_tuple_dict = {}
            TravelGroupBedPreferenceMixin.BED_INCLUDE_EXCLUDE_TAGS[species] = age_tag_tuple_dict
            for (age, tags) in age_tags_dict.items():
                (priority_tags, default_tags) = tags
                (excluded_tags, conditional_exclusions) = temp_exclude_tags[species][age]
                age_tag_tuple_dict[age] = (frozenset(priority_tags), frozenset(default_tags), frozenset(excluded_tags), conditional_exclusions)

    BED_ASSIGNMENT_DATA = TunableList(description="""
        Data used to automatically assign available beds to sims.
        If a specific age/species combination appears in multiple entries,
        the bed tags and exclude bed tags will be the union of all applicable sets.
        """, tunable=TunableTuple(age=TunableEnumSet(description="""
                Ages of sims that should use this bed assignment data.
                """, enum_type=Age, enum_default=Age.YOUNGADULT), species=TunableEnumSet(description="""
                Species of sims that should use this bed assignment data.
                """, enum_type=SpeciesExtended, enum_default=SpeciesExtended.HUMAN, invalid_enums=(SpeciesExtended.INVALID,)), priority_tags=TunableSet(description="""
                This set, which can be empty, are the first type of beds to attempt to fill.
                """, tunable=TunableEnumWithFilter(tunable_type=tag.Tag, default=tag.Tag.INVALID, filter_prefixes=BED_PREFIX_FILTER)), bed_tags=TunableSet(description="""
                Tags that indicate an object is a suitable bed for this age/species.
                """, tunable=TunableEnumWithFilter(tunable_type=tag.Tag, default=tag.Tag.INVALID, filter_prefixes=BED_PREFIX_FILTER)), exclude_bed_tags=TunableSet(description="""
                Tags that indicate a bed isn't suitable for this age/species even if it has
                tags in bed_tags.
                """, tunable=TunableEnumWithFilter(tunable_type=tag.Tag, default=tag.Tag.INVALID, filter_prefixes=BED_PREFIX_FILTER)), excluded_tags_when_ages_present=TunableMapping(key_type=TunableEnumEntry(tunable_type=Age, default=Age.ADULT), value_type=TunableSet(description="""
                    Tags that indicate a bed isn't suitable for this age/species 
                    if the given Age is present in the SimInfos.
                    """, tunable=TunableEnumWithFilter(tunable_type=tag.Tag, default=tag.Tag.INVALID, filter_prefixes=BED_PREFIX_FILTER)))), callback=_bed_assignment_tuning_loaded_callback)
    MISSING_NECESSARY_BEDS = UiDialogNotification.TunableFactory(description="""
        This TNS will appear when starting a TravelGroup that uses this mixin OR when exiting BB on the
        TravelGroup's lot when there are more sims than beds.
        """)
    BED_PREFERENCE_TAG = TunableEnumEntry(description="""
        The preference tag used to claim beds for autonomous use.
        """, tunable_type=ObjectPreferenceTag, default=ObjectPreferenceTag.INVALID, invalid_enums=(ObjectPreferenceTag.INVALID,))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._has_sent_bed_warning = False

    def _copy_household_object_preferences(self, household:'Household', zone_id:'int') -> 'None':
        if household is None:
            logger.error('TravelGroup occurring at unoccupied lot: {}', zone_id)
        self.object_preference_tracker = copy(household.object_preference_tracker)
        self.object_preference_tracker.owner = self

    def _show_bed_tns(self, num_sims_without_beds:'int') -> 'None':
        if num_sims_without_beds > 0:
            if not self._has_sent_bed_warning:
                active_sim_info = services.active_sim_info()
                notification = self.MISSING_NECESSARY_BEDS(active_sim_info, resolver=SingleSimResolver(active_sim_info))
                notification.show_dialog(additional_tokens=(num_sims_without_beds,))
                self._has_sent_bed_warning = True

    def _get_sims_who_share_beds(self, sims_eligible_for_bed:'List[SimInfo]', double_bed_count:'int') -> 'Set[Tuple[SimInfo, SimInfo]]':
        grouped_sims = set()
        sims_assigned_partners = set()
        for sim_info in sims_eligible_for_bed:
            if len(sims_assigned_partners)/2 == double_bed_count:
                break
            if sim_info in sims_assigned_partners:
                continue
            for partner_sim_info in sim_info.significant_other_sim_info_gen():
                if partner_sim_info in sims_eligible_for_bed and partner_sim_info not in sims_assigned_partners:
                    grouped_sims.add((sim_info, partner_sim_info))
                    sims_assigned_partners.add(sim_info)
                    sims_assigned_partners.add(partner_sim_info)
                    break
        return grouped_sims

    def assign_beds(self, sim_infos:'Optional[List[SimInfo]]'=None, avoid_id:'Optional[int]'=None) -> 'None':
        if self.zone_id != services.current_zone_id():
            return
        sim_infos = sim_infos or list(self)
        tags_to_sim_infos = defaultdict(list)
        bed_preference_tag = TravelGroupBedPreferenceMixin.BED_PREFERENCE_TAG
        for sim_info in sim_infos:
            (object_id, _) = self.object_preference_tracker.get_restricted_object(sim_info.sim_id, bed_preference_tag)
            if object_id is not None:
                continue
            age_dict = TravelGroupBedPreferenceMixin.BED_INCLUDE_EXCLUDE_TAGS.get(sim_info.extended_species)
            if age_dict is None:
                continue
            tag_tuple = age_dict.get(sim_info.age)
            if tag_tuple is None:
                continue
            tags_to_sim_infos[tag_tuple].append(sim_info)
        ages_present = set(sim_info.age for sim_info in self)
        object_manager = services.object_manager()
        for (tags, sim_infos) in tags_to_sim_infos.items():
            (priority_tags, include_tags, exclude_tags, conditional_exclusions) = tags
            all_excluded_tags = set(exclude_tags)
            for age in ages_present:
                if age in conditional_exclusions:
                    all_excluded_tags.update(conditional_exclusions[age])
            possible_beds = object_manager.get_objects_matching_tags_with_exclusion(priority_tags.union(include_tags), all_excluded_tags, match_any=True, check_child_and_parent_objects=True)
            available_beds = [bed for bed in possible_beds if bed.id != avoid_id and not self.object_preference_tracker.get_restricted_sims(bed.id, bed_preference_tag)]

            def bed_sort(bed:'GameObject') -> 'bool':
                if bed.has_any_tag(priority_tags):
                    return True
                elif bed.parent and bed.parent.has_any_tag(priority_tags):
                    return True
                return False

            available_beds.sort(key=bed_sort)
            if not available_beds:
                self._show_bed_tns(len(sim_infos))
            else:
                multi_sim_beds = [bed for bed in available_beds if len(bed.restrict_autonomy_preference_parts) > 1]
                single_beds = [bed for bed in available_beds if bed not in multi_sim_beds]
                sims_who_share_beds = self._get_sims_who_share_beds(sim_infos, len(multi_sim_beds))
                sims_who_share_beds_full_set = set(itertools.chain.from_iterable(sims_who_share_beds))
                sims_who_dont_share_beds = set(sim_infos).difference(sims_who_share_beds_full_set)
                for sim_info in sims_who_dont_share_beds.copy():
                    if not single_beds:
                        break
                    sims_who_dont_share_beds.remove(sim_info)
                    self.object_preference_tracker.set_object_restriction(sim_info.sim_id, single_beds.pop(), bed_preference_tag)
                for grouped_sim_infos in sims_who_share_beds.copy():
                    if not multi_sim_beds:
                        break
                    sims_who_share_beds.remove(grouped_sim_infos)
                    ids_as_list = list(sim_info.sim_id for sim_info in grouped_sim_infos)
                    self.object_preference_tracker.set_object_restriction(ids_as_list[0], multi_sim_beds.pop(), bed_preference_tag, additional_sims=ids_as_list[1:])
                remaining_sim_infos = set(itertools.chain.from_iterable(sims_who_share_beds)).union(sims_who_dont_share_beds)
                remaining_beds = single_beds + multi_sim_beds
                for sim_info in remaining_sim_infos.copy():
                    if not remaining_beds:
                        break
                    remaining_sim_infos.remove(sim_info)
                    self.object_preference_tracker.set_object_restriction(sim_info.sim_id, remaining_beds.pop(), bed_preference_tag)
                if remaining_sim_infos:
                    self._show_bed_tns(len(remaining_sim_infos))

    def assign_bed(self, sim_id:'int', avoid_id:'Optional[int]'=None) -> 'bool':
        (existing_claimed_object, subroot_index) = self.object_preference_tracker.get_restricted_object(sim_id, TravelGroupBedPreferenceMixin.BED_PREFERENCE_TAG)
        if existing_claimed_object is not None:
            self.object_preference_tracker.clear_restriction(existing_claimed_object, subroot_index)
        if self.zone_id == services.current_zone_id():
            for sim_info in self:
                if sim_info.sim_id == sim_id:
                    self.assign_beds((sim_info,), avoid_id=avoid_id)
                    return True
        return False

    def clear_object_preferences(self, sim_info:'SimInfo', zone_id:'int') -> 'None':
        self.object_preference_tracker.clear_sim_restriction(sim_info.sim_id, zone_id=zone_id)

    def reset_object_preferences(self, zone_id:'int', household:'Optional[Household]') -> 'None':
        roommate_service = services.get_roommate_service()
        if roommate_service is not None:
            roommate_service.copy_new_bed_assignments(self.object_preference_tracker, zone_id)
        if zone_id == services.current_zone_id():
            object_ids_with_preference = self.object_preference_tracker.get_preferred_object_ids()
            if household is not None:
                object_ids_with_preference.update(household.object_preference_tracker.get_preferred_object_ids())
            object_manager = services.object_manager()
            for object_id in object_ids_with_preference:
                object_instance = object_manager.get(object_id)
                if object_instance is not None:
                    object_instance.update_object_tooltip()
            if roommate_service is not None:
                roommate_service.assign_beds_for_current_zone()

    def _load_custom_travel_group(self, travel_group_proto:'TravelGroupData', reader:'Optional[DefaultPropertyStreamReader]') -> 'None':
        super()._load_custom_travel_group(travel_group_proto, reader)
        if reader is None:
            return
        self._has_sent_bed_warning = reader.read_bool(SENT_BED_WARNING_TOKEN, False)

    def _save_custom_travel_group(self, travel_group_proto:'TravelGroupData', writer:'PropertyStreamWriter') -> 'None':
        super()._save_custom_travel_group(travel_group_proto, writer)
        writer.write_bool(SENT_BED_WARNING_TOKEN, self._has_sent_bed_warning)

