# Decompiled with unpyc3
from __future__ import annotations
from event_testing.results import TestResult
from sims4.tuning.dynamic_enum import DynamicEnum
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from protocolbuffers.FileSerialization_pb2 import SaveGameData
from dataclasses import dataclass
from distributor.ops import ShowSimCompetitionSelector, ShowSimCompetitionResults
from distributor.rollback import ProtocolBufferRollback
from distributor.shared_messages import IconInfoData, create_icon_info_msg
from event_testing.resolver import SingleSimResolver
from event_testing.tests import TunableTestSetWithTooltip, TunableTestSet
from interactions.utils.tunable_icon import TunableIconAllPacks
from protocolbuffers import GameplaySaveData_pb2
from protocolbuffers.Consts_pb2 import FUNDS_EVENT_COST, FUNDS_EVENET_REWARD
from sims.sim_info_types import Species
from sims4 import log
from sims4.localization import TunableLocalizedStringFactory, LocalizationHelperTuning
from sims4.resources import CompoundTypes
from sims4.service_manager import Service
from sims4.tuning.tunable import TunableList, TunableTuple, Tunable, HasTunableFactory, AutoFactoryInit, TunableReference, TunableMapping, OptionalTunable, TunableEnumEntry, TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes
from sims4.utils import classproperty
from situations.bouncer.bouncer_types import RequestSpawningOption, BouncerRequestPriority
from situations.situation_guest_list import SituationGuestList, SituationGuestInfo, SituationInvitationPurpose
from snippets import define_snippet
from ui.ui_dialog_picker import UiSimPicker, UiSkillsSimPicker, SimPickerRow, ObjectPickerRow, UiObjectPicker
import distributor.system
import persistence_error_types
import services
import sims4.resources
import tag
logger = sims4.log.Logger('SimCompetitions', default_owner='sersanchez')

class TournamentType(DynamicEnum):
    INVALID = 0

class SimCompetitionPlacement(TunableTuple):

    def __init__(self, *args, **kwargs):
        super().__init__(name=TunableLocalizedStringFactory(description="""
                The name of this placement.
                """, export_modes=ExportModes.All), narrative_description=TunableLocalizedStringFactory(description="""
                The description of this placement, used in the results
                screen.
                """, export_modes=ExportModes.All), icon=TunableIconAllPacks(description="""
                The icon image to be displayed.
                """, export_modes=ExportModes.All), large_icon=TunableIconAllPacks(description="""
                A large version of the icon image to be displayed.
                """, export_modes=ExportModes.All), simoleon_amount=Tunable(description="""
                The simoleon amount given when earning this reward.

                Note: this amount does NOT need to be tuned in
                the loot in order to be given.
                """, tunable_type=int, default=0, export_modes=ExportModes.All), loots=TunableList(description="""
                The loots that will be rewarded alongside the simoleon amount.
                """, tunable=TunableReference(description="""
                    A loot that will be rewarded.
                    """, pack_safe=True, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)), export_modes=(ExportModes.ServerXML,)), medal_name=TunableLocalizedStringFactory(description="""
                The name we will use for the medal itself, including the word 'medal'.
                For example, \"Gold Medal\", or \"No Medal\".
                """, export_modes=ExportModes.All), results_title_text=TunableLocalizedStringFactory(description="""
                The text we will use in the results screen when we get this placement.
                
                For example, \"First Place!\", or \"Try Again!\".
                """, export_modes=ExportModes.All), frame_name=Tunable(description="""
                The frame label (NOT number) from the UI .fla file(s) that we want to 
                use for this placement. Determines various colors, effects, etc.
                """, tunable_type=str, default='', export_modes=ExportModes.All), associated_sim_trait=TunableReference(description="""
                The trait that, if present on the sim, indicates that the sim has earned this placement before.
                NOTE: this does NOT give the sim the trait, it only looks for this trait when loading
                the sim's data.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), export_modes=(ExportModes.ServerXML,)), **kwargs)

class SimCompetitionSkillRequirement(TunableTuple):

    def __init__(self, *args, **kwargs):
        super().__init__(skill=TunableReference(description="""
                The skill this requirement checks against.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',), pack_safe=True, export_modes=ExportModes.All), recommended_level=Tunable(description="""
                The recommended level of specified skill for the competitor.
                """, tunable_type=int, default=0, export_modes=ExportModes.All), **kwargs)

class SimCompetition(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'title': TunableLocalizedStringFactory(description="""
            The title of this competition.
            """, export_modes=ExportModes.All), 'show_title': Tunable(description="""
            Do we want to display the title for this competition?
            """, tunable_type=bool, default=True, export_modes=ExportModes.All), 'competition_description': TunableLocalizedStringFactory(description="""
            The description of this competition.
            """, export_modes=ExportModes.All), 'entry_fee': Tunable(description="""
            The fee that must be paid to enter the competition.
            """, tunable_type=int, default=0, export_modes=ExportModes.All), 'sim_skill_requirements': TunableList(description="""
            A list of all skill requirements recommended for the
            sim entering this competition.
            """, tunable=SimCompetitionSkillRequirement(description="""
                A single skill requirement for the competition.
                """, export_class_name='SimCompetitionSkillRequirement'), export_modes=ExportModes.All), 'competition_start_loot_actions': TunableList(description="""
            A list of loot actions to apply to the sim that is
            participating in a competition when the competition starts.
            """, tunable=TunableReference(description="""
                A loot actions instance to apply to the sim when the competition starts.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True), export_modes=(ExportModes.ServerXML,)), 'placements': TunableList(description="""
            A list of all the possible placements the competitors can get,
            in descending order. Should include non-placement. Needs to have as many placements as the 
            tournament has rounds plus one.
            """, tunable=SimCompetitionPlacement(description="""
                A single placement in the competition.
                """, export_class_name='SimCompetitionPlacement'), export_modes=ExportModes.All), 'availability_tests': TunableTestSetWithTooltip(description="""
            The tests that determine if this competition is available.
            
            Should include both general availability and competitor
            specific availability.
            """, export_modes=(ExportModes.ServerXML,)), 'hero_image': TunableIconAllPacks(description="""
            The hero image (larger image) used for this
            competition.
            """, export_modes=ExportModes.All), 'cropped_hero_image': TunableIconAllPacks(description="""
            A cropped version of the hero image.
            """, export_modes=ExportModes.All), 'icon': TunableIconAllPacks(description="""
            The icon used to represent this competition.
            """, export_modes=ExportModes.All), 'prerequisite_tests': TunableTestSetWithTooltip(description="""
            The tests to determine if the given participants have
            met all of the prerequisites, such as completing other competitions.
            """, export_modes=(ExportModes.ServerXML,)), 'competition_situation': OptionalTunable(description="""
            The situation to put sims in when they are in the competition.
            """, tunable=TunablePackSafeReference(description="""
                The situation to put sims in when they are in the competition.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION)))}

(SimCompetitionReference, SimCompetitionSnippet) = define_snippet('Sim_Competition', SimCompetition.TunableFactory())

class SimCompetitionCategory(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'name': TunableLocalizedStringFactory(description="""
            The name of this competition category.
            """, export_modes=ExportModes.All), 'competition_levels': TunableList(description="""
            Competitions that are in this category.
            """, tunable=SimCompetitionReference(description="""
                A competition in this category.
                """), export_modes=ExportModes.All), 'competition_object': OptionalTunable(description="""
            Information about an object to be used for the duration of the competition.
            """, tunable=TunableTuple(object_picker=UiObjectPicker.TunableFactory(description="""
                    The object picker dialog used to select an additional item that will be used in the tournament.
                    """), object_tag=TunableEnumEntry(description="""
                    The object tag to find required objects.
                    """, tunable_type=tag.Tag, default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,)))), 'sim_picker_exclusion_tests': TunableTestSet(description="""
            Tests used to determine if a given sim will be skipped in the assignee picker.
            """, export_modes=(ExportModes.ServerXML,)), 'tournament_category': TunableEnumEntry(description="""
            The tournament category.
            """, tunable_type=TournamentType, default=TournamentType.INVALID, invalid_enums=(TournamentType.INVALID,), export_modes=ExportModes.All), 'no_competition_selected_hero_image': TunableIconAllPacks(description="""
            The hero image (larger image) shown when there is no competition
            selected.
            """, export_modes=ExportModes.All), 'no_competition_selected_title': TunableLocalizedStringFactory(description="""
            The name shown when no competition is selected.
            """, export_modes=ExportModes.All), 'no_competition_selected_description': TunableLocalizedStringFactory(description="""
            The description shown when no competition is selected.
            """, export_modes=ExportModes.All)}

(SimCompetitionCategoryReference, SimCompetitionCategorySnippet) = define_snippet('Sim_Competition_Category', SimCompetitionCategory.TunableFactory())

@dataclass(frozen=True)
class _ActiveSimCompetitionInformation:
    __annotations__['competition_id'] = 'int'
    __annotations__['sim_id'] = 'int'
    __annotations__['situation_id'] = 'int'
    __annotations__['default_object_id'] = 'int'
    __annotations__['object_tag'] = 'tag.Tag'

class SimCompetitionService(Service):
    COMPETITION_CATEGORIES = TunableList(description="""
        A list of each competition category and its associated data.
        """, tunable=SimCompetitionCategoryReference(description="""
            A sim competition category.
            """, pack_safe=True), export_modes=ExportModes.All)
    MOODS_TOOLTIPS = TunableMapping(description="""
        A mapping between moods and their associated tooltip when
        the player hovers over an assignee with that mood.
        """, key_type=TunableReference(description="""
            The mood the assignee that the player hovered over has.
            """, manager=services.get_instance_manager(sims4.resources.Types.MOOD), pack_safe=True), value_type=TunableLocalizedStringFactory(description="""
            The tooltip to use for the given mood.
            """), export_modes=(ExportModes.ServerXML,))
    ASSIGNEE_PICKER = UiSkillsSimPicker.TunableFactory(description="""
        The picker dialog to show when selecting the Sim that should participate in the competition.
        """, locked_args={'skills': None, 'include_mood': True, 'should_show_names': False, 'display_filter': False}, export_modes=(ExportModes.ServerXML,))

    def __init__(self):
        self._active_competitions = set()
        self._competitions_by_id = dict()
        self._category_by_id = dict()
        for category in self.COMPETITION_CATEGORIES:
            for competition in category.competition_levels:
                self._competitions_by_id[competition.guid64] = competition
                self._category_by_id[competition.guid64] = category
        self._highest_placements_for_sim = dict()

    def show_competition_selector_ui(self, category, participant_sim) -> 'None':
        for category_data in self.COMPETITION_CATEGORIES:
            if category_data.tournament_category == category:
                selected_category = category_data
                (valid_sims, _) = self._get_all_active_household_sim_infos_for_species_and_tests(Species.HUMAN, selected_category.sim_picker_exclusion_tests, [])
                active_sim = participant_sim
                selected_sim = participant_sim
                if selected_sim not in valid_sims:
                    selected_sim = valid_sims[0] if len(valid_sims) > 0 else None
                (name, icon, selected_object_id) = (None, None, None)
                if selected_category.competition_object is not None and selected_sim is not None:
                    sim = services.sim_info_manager().get(selected_sim.sim_id).get_sim_instance()
                    if sim is not None:
                        valid_objects = sim.inventory_component.get_objects_by_tag(selected_category.competition_object.object_tag)
                        selected_object = valid_objects[0] if valid_objects is not None and len(valid_objects) > 0 else None
                        if selected_object is not None:
                            selected_object_id = selected_object.id
                            name = LocalizationHelperTuning.get_object_name(selected_object)
                            icon = create_icon_info_msg(IconInfoData(obj_instance=selected_object))
                if selected_sim not in valid_sims:
                    selected_sim = valid_sims[0] if len(valid_sims) > 0 else None
                op = ShowSimCompetitionSelector(False, selected_category, self.MOODS_TOOLTIPS, selected_sim, selected_object_id, icon, name)
                distributor.system.Distributor.instance().add_op(active_sim, op)
                return

    def pick_new_assignee(self, current_object_id:'int', current_competition_id:'int') -> 'None':

        def on_assignee_selected(dialog:'UiSimPicker') -> 'None':
            if not dialog.accepted:
                return
            selected_rows = dialog.get_result_tags()
            if selected_rows and not len(selected_rows) <= 0 or selected_rows[0] is None:
                return
            selected_category = self.try_get_category_by_id(current_competition_id)
            if selected_category is None:
                return
            selected_sim = selected_rows[0]
            (name, icon, selected_object_id) = (None, None, None)
            if selected_category.competition_object is not None:
                sim = services.sim_info_manager().get(selected_sim.sim_id).get_sim_instance()
                current_object = sim.inventory_component.try_get_item_by_id(current_object_id)
                if current_object is not None:
                    selected_object_id = current_object.id
                    name = LocalizationHelperTuning.get_object_name(current_object)
                    icon = create_icon_info_msg(IconInfoData(obj_instance=current_object))
                else:
                    valid_objects = sim.inventory_component.get_objects_by_tag(selected_category.competition_object.object_tag)
                    selected_object = valid_objects[0] if valid_objects is not None and len(valid_objects) > 0 else None
                    if selected_object is not None:
                        selected_object_id = selected_object.id
                        name = LocalizationHelperTuning.get_object_name(selected_object)
                        icon = create_icon_info_msg(IconInfoData(obj_instance=selected_object))
            op = ShowSimCompetitionSelector(True, selected_category, self.MOODS_TOOLTIPS, selected_sim, selected_object_id, icon, name)
            distributor.system.Distributor.instance().add_op(services.active_sim_info(), op)

        selected_competition = self.try_get_competition_by_id(current_competition_id)
        if selected_competition is None:
            return
        selected_category = self.try_get_category_by_id(current_competition_id)
        if selected_category is None:
            return
        skill_list = selected_competition.sim_skill_requirements
        skills = [x.skill for x in skill_list]
        selected_category = self.try_get_category_by_id(current_competition_id)
        if selected_category is None:
            return
        dialog = self.ASSIGNEE_PICKER(services.active_sim_info())
        dialog.skills = skills
        dialog.include_mood = True
        (valid_sim_infos, invalid_sim_data) = self._get_all_active_household_sim_infos_for_species_and_tests(Species.HUMAN, selected_category.sim_picker_exclusion_tests, selected_competition.availability_tests)
        for sim_info in valid_sim_infos:
            dialog.add_row(SimPickerRow(sim_info.sim_id, tag=sim_info))
        for (sim_info, test_result) in invalid_sim_data:
            if test_result is not None and test_result.tooltip is not None:
                invalid_sim_row = SimPickerRow(sim_info.sim_id, tag=sim_info)
                invalid_sim_row.is_enable = False
                invalid_sim_row.row_tooltip = lambda *_, t=test_result.tooltip(sim_info): t
                dialog.add_row(invalid_sim_row)
        dialog.add_listener(on_assignee_selected)
        dialog.show_dialog()

    def pick_new_object(self, current_sim:'SimInfo', current_competition_id:'int') -> 'None':

        def on_object_selected(dialog:'UiSimPicker') -> 'None':
            if not dialog.accepted:
                return
            selected_rows = dialog.get_result_tags()
            if selected_rows and not len(selected_rows) <= 0 or selected_rows[0] is None:
                return
            selected_category = self.try_get_category_by_id(current_competition_id)
            if selected_category is None:
                return
            selected_object = selected_rows[0]
            name = LocalizationHelperTuning.get_object_name(selected_object)
            icon = create_icon_info_msg(IconInfoData(obj_instance=selected_object))
            op = ShowSimCompetitionSelector(True, selected_category, self.MOODS_TOOLTIPS, current_sim, selected_object.id, icon, name)
            distributor.system.Distributor.instance().add_op(services.active_sim_info(), op)

        selected_competition = self.try_get_competition_by_id(current_competition_id)
        if selected_competition is None:
            return
        selected_category = self.try_get_category_by_id(current_competition_id)
        if selected_category is None:
            return
        dialog = selected_category.competition_object.object_picker(services.active_sim_info())
        sim = services.sim_info_manager().get(current_sim.sim_id).get_sim_instance()
        for obj in sim.inventory_component.get_objects_by_tag(selected_category.competition_object.object_tag):
            icon_info = IconInfoData(obj_instance=obj)
            dialog.add_row(ObjectPickerRow(object_id=obj.id, name=LocalizationHelperTuning.get_object_name(obj), def_id=obj.definition.id, icon_info=icon_info, tag=obj))
        dialog.add_listener(on_object_selected)
        dialog.show_dialog()

    def _get_all_active_household_sim_infos_for_species_and_tests(self, species:'Species', exclusion_tests:'TunableTestSet', availability_tests:'TunableTestSet') -> 'Tuple[List[SimInfo], List[Tuple[SimInfo, Optional[TestResult]]]]':
        valid_sim_infos = []
        invalid_sim_infos = []
        for sim_info in services.active_household().sim_info_gen():
            if sim_info.species != species:
                continue
            resolver = SingleSimResolver(sim_info)
            exclusion_tests_result = exclusion_tests.run_tests(resolver) if len(exclusion_tests) > 0 else None
            availability_tests_result = availability_tests.run_tests(resolver) if len(availability_tests) > 0 else None
            if (len(exclusion_tests) <= 0 or exclusion_tests.run_tests(resolver)) and (len(availability_tests) <= 0 or availability_tests.run_tests(resolver)):
                valid_sim_infos.append(sim_info)
            else:
                test_result_to_return = None
                if exclusion_tests_result is not None and not exclusion_tests_result:
                    test_result_to_return = exclusion_tests_result
                elif availability_tests_result is not None:
                    if not availability_tests_result:
                        test_result_to_return = availability_tests_result
                invalid_sim_infos.append((sim_info, test_result_to_return))
        return (valid_sim_infos, invalid_sim_infos)

    def get_all_competition_ids(self):
        return self._competitions_by_id.keys()

    def try_get_competition_by_id(self, competition_id:'int') -> 'Optional[SimCompetition]':
        return self._competitions_by_id.get(competition_id, None)

    def try_get_category_by_id(self, competition_id:'int') -> 'Optional[SimCompetitionCategoryReference]':
        return self._category_by_id.get(competition_id, None)

    def try_get_highest_placement(self, sim_id:'int', competition_id:'int') -> 'Optional[int]':
        placements = self._highest_placements_for_sim.get(sim_id)
        if placements is not None:
            local_placement = placements.get(competition_id)
            if local_placement is not None:
                return local_placement
        competition = self.try_get_competition_by_id(competition_id)
        if competition is None:
            return
        placement_traits = [placement.associated_sim_trait for placement in competition.placements]
        sim_info = services.sim_info_manager().get(sim_id)
        for (index, placement_trait) in enumerate(placement_traits):
            if sim_info.has_trait(placement_trait):
                self._try_save_highest_placement_for_sim(competition_id, sim_info, index)
                return index

    def has_medaled(self, horse_id:'int', competition_id:'int') -> 'bool':
        competition = self.try_get_competition_by_id(competition_id)
        if competition is None:
            return False
        placement = self.try_get_highest_placement(horse_id, competition_id)
        return placement is not None and placement < len(competition.placements) - 1

    def _get_unlocked_competitions(self, selected_sim:'SimInfo') -> 'Set[SimCompetition]':
        resolver = SingleSimResolver(selected_sim)
        unlocked_competitions = set()
        for category in self.COMPETITION_CATEGORIES:
            for competition in category.competition_levels:
                prereq_tests = competition.prerequisite_tests
                if prereq_tests is None or prereq_tests.run_tests(resolver):
                    unlocked_competitions.add(competition)
        return unlocked_competitions

    def _register_active_competition(self, competition_id:'int', situation_id:'int', sim_id:'int', default_object_id:'int', object_tag:'tag.Tag'):
        competition_info = _ActiveSimCompetitionInformation(competition_id, sim_id, situation_id, default_object_id, object_tag)
        self._active_competitions.add(competition_info)

    def start_competition(self, competition_id:'int', selected_sim:'SimInfo', selected_object_id:'int'=None) -> 'None':
        selected_competition = self.try_get_competition_by_id(competition_id)
        if selected_competition is None:
            return
        temp_info = _ActiveSimCompetitionInformation(competition_id, selected_sim.sim_id, 0, 0, None)
        if temp_info in self._active_competitions:
            return
        selected_category = self.try_get_category_by_id(competition_id)
        (default_object_id, object_tag) = (None, None)
        if selected_category is not None and selected_category.competition_object is not None:
            favorites_tracker = selected_sim.favorites_tracker
            object_tag = selected_category.competition_object.object_tag
            default_object_id = favorites_tracker.get_favorite_object_id(object_tag)
            favorites_tracker.set_favorite(object_tag, obj_id=selected_object_id)
        services.active_household().funds.try_remove_amount(selected_competition.entry_fee, FUNDS_EVENT_COST)
        resolver = SingleSimResolver(selected_sim)
        for loot_action in selected_competition.competition_start_loot_actions:
            loot_action.apply_to_resolver(resolver)
        situation_manager = services.get_zone_situation_manager()
        guest_list = SituationGuestList(False, selected_sim.id, filter_requesting_sim_id=selected_sim.id)
        guest_info = SituationGuestInfo(selected_sim.id, selected_competition.competition_situation.main_competitor_job_and_role_states.job, RequestSpawningOption.DONT_CARE, BouncerRequestPriority.EVENT_VIP)
        guest_list.add_guest_info(guest_info)
        situation_id = situation_manager.create_situation(selected_competition.competition_situation, guest_list=guest_list, spawn_sims_during_zone_spin_up=True, user_facing=True)
        self._register_active_competition(competition_id, situation_id, selected_sim.sim_id, default_object_id, object_tag)

    def end_competition(self, situation_id:'int', matches_won:'int') -> 'None':
        competition_info = None
        for competition in self._active_competitions:
            if competition.situation_id == situation_id:
                competition_info = competition
                break
        self._active_competitions.discard(competition_info)
        if competition_info is not None and competition_info.object_tag is not None:
            sim_info = services.sim_info_manager().get(competition_info.sim_id)
            if sim_info is not None:
                favorites_tracker = sim_info.favorites_tracker
                favorites_tracker.set_favorite(competition_info.object_tag, obj_id=competition_info.default_object_id)
        if competition_info is None:
            return
        selected_competition = self.try_get_competition_by_id(competition_info.competition_id)
        selected_sim = services.sim_info_manager().get(competition_info.sim_id)
        resolver = SingleSimResolver(selected_sim)
        previously_unlocked_competitions = self._get_unlocked_competitions(selected_sim)
        placement_index = -(matches_won + 1)
        selected_placement = selected_competition.placements[placement_index]
        placement_index = len(selected_competition.placements) + placement_index
        self._try_save_highest_placement_for_sim(competition_info.competition_id, selected_sim, placement_index)
        services.active_household().funds.add(selected_placement.simoleon_amount, FUNDS_EVENET_REWARD)
        for loot in selected_placement.loots:
            loot.apply_to_resolver(resolver)
        currently_unlocked_competitions = self._get_unlocked_competitions(selected_sim)
        unlocked_competition = None
        for competition in currently_unlocked_competitions:
            if competition not in previously_unlocked_competitions:
                unlocked_competition = competition
                break
        op = ShowSimCompetitionResults(selected_sim, selected_competition, placement_index, unlocked_competition)
        distributor.system.Distributor.instance().add_op(services.active_sim_info(), op)

    def _try_save_highest_placement_for_sim(self, competition_id:'int', sim:'SimInfo', selected_placement_index:'int') -> 'None':
        if sim.sim_id not in self._highest_placements_for_sim:
            self._highest_placements_for_sim[sim.sim_id] = dict()
        highest_placements = self._highest_placements_for_sim[sim.sim_id]
        highest_placement = highest_placements.get(competition_id)
        if highest_placement is None or selected_placement_index < highest_placement:
            highest_placements[competition_id] = selected_placement_index

    @classproperty
    def save_error_code(cls):
        return persistence_error_types.ErrorCodes.SERVICE_SAVE_FAILED_SIM_COMPETITION_SERVICE

    def save(self, save_slot_data:'SaveGameData'=None, **kwargs):
        competition_proto = GameplaySaveData_pb2.PersistableSimCompetitionService()
        for competition_information in self._active_competitions:
            with ProtocolBufferRollback(competition_proto.competitions) as entry:
                entry.competition_id = competition_information.competition_id
                entry.sim_id = competition_information.sim_id
                entry.situation_id = competition_information.situation_id
                entry.default_object_id = 0 if competition_information.default_object_id is None else competition_information.default_object_id
                entry.object_tag = competition_information.object_tag
        for (sim_id, placements) in self._highest_placements_for_sim.items():
            with ProtocolBufferRollback(competition_proto.sim_placements) as entry:
                entry.sim_id = sim_id
                for (competition_id, placement) in placements.items():
                    with ProtocolBufferRollback(entry.placements) as placement_entry:
                        placement_entry.competition_id = competition_id
                        placement_entry.highest_placement = placement
        save_slot_data.gameplay_data.sim_competition_service = competition_proto

    def load(self, **_):
        save_slot_data = services.get_persistence_service().get_save_slot_proto_buff()
        for entry in save_slot_data.gameplay_data.sim_competition_service.competitions:
            self._register_active_competition(entry.competition_id, entry.situation_id, entry.sim_id, entry.default_object_id if entry.default_object_id != 0 else None, entry.object_tag)
        for entry in save_slot_data.gameplay_data.sim_competition_service.sim_placements:
            placement_data = dict()
            for placement_entry in entry.placements:
                placement_data[placement_entry.competition_id] = placement_entry.highest_placement
            self._highest_placements_for_sim[entry.sim_id] = placement_data

