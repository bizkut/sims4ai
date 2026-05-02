# Decompiled with unpyc3
from __future__ import annotations
from aspirations.aspiration_types import AspriationType
from event_testing import objective_tuning
from event_testing.milestone import Milestone
from event_testing.resolver import SingleSimResolver, GlobalResolver
from event_testing.tests import TunableTestSet
from interactions.utils.display_mixin import get_display_mixin
from sims.sim_info_types import Age
from relationships.relationship_enums import RelationshipType
from sims4.tuning.instances import HashedTunedInstanceMetaclass, lock_instance_tunables, TuningClassMixin
from sims4.tuning.tunable import TunableEnumEntry, TunableSet, OptionalTunable, TunableReference, TunableTuple
from sims4.tuning.tunable_base import GroupNames, SourceQueries
from sims4.utils import blueprintmethod, constproperty
from singletons import DEFAULT
from ui.ui_dialog import UiDialogResponse
from ui.ui_dialog_notification import UiDialogNotification
import enum
import itertools
import server.online_tests
import services
import sims4.localization
import sims4.log
import sims4.tuning.tunable
import ui.screen_slam
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from event_testing.event_data_tracker import EventDataTracker
    from event_testing.resolver import DataResolver
    from sims.sim_info import SimInfo
logger = sims4.log.Logger('AspirationTuning')

class AspirationValidAgeType(enum.Int):
    INVALID = 0
    TODDLER_ONLY = Age.TODDLER
    CHILD_ONLY = Age.CHILD
    TEEN_ONLY = Age.TEEN
    TEEN_OR_OLDER = Age.TEEN.value | Age.YOUNGADULT.value | Age.ADULT.value | Age.ELDER.value

class AspirationBasic(TuningClassMixin, Milestone, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION)):
    INSTANCE_SUBCLASSES_ONLY = True
    INSTANCE_TUNABLES = {'do_not_register_events_on_load': sims4.tuning.tunable.Tunable(description="""
            If checked we will not register these events on load.
            
            This should be checked for all aspirations that are part of an
            aspiration track.
            """, tunable_type=bool, default=False), 'screen_slam': OptionalTunable(description="""
            Which screen slam to show when this aspiration is complete.
            Localization Tokens: Sim - {0.SimFirstName}, Milestone Name - 
            {1.String}, Aspiration Track Name - {2.String}. 
            Works with Full Aspirations and Career Aspirations only.
            """, tunable=ui.screen_slam.TunableScreenSlamSnippet(), tuning_group=GroupNames.UI), 'testable_screen_slam': OptionalTunable(description="""
            Which screen slam to show when this aspiration is complete AND
            all tests have passed.
            Works with Timed Aspirations only.
            """, tunable=TunableTuple(screen_slam=ui.screen_slam.TunableScreenSlamSnippet(), tests=TunableTestSet(description='Tests that have to pass for the screen slam to show.')), tuning_group=GroupNames.UI)}

    def __init__(self, init_blueprint_func=None):
        if init_blueprint_func is not None:
            init_blueprint_func(self)

    @blueprintmethod
    def handle_event(self, sim_info:'SimInfo', event:'EventDataTracker', resolver:'DataResolver') -> 'None':
        if sim_info is not None and sim_info.aspiration_tracker is not None:
            sim_info.aspiration_tracker.handle_event(self, event, resolver)

    @constproperty
    def aspiration_type():
        return AspriationType.BASIC

    @blueprintmethod
    def register_callbacks(self, additional_objectives:'objective_tuning'=[]) -> 'None':
        objectives = itertools.chain(self.objectives, additional_objectives)
        tests = [objective.objective_test for objective in objectives]
        services.get_event_manager().register_tests(self, tests)

    @blueprintmethod
    def setup_aspiration(self, event_data_tracker:'EventDataTracker', additional_objectives:'objective_tuning') -> 'None':
        for objective in itertools.chain(self.objectives, additional_objectives):
            objective.setup_objective(event_data_tracker, self)

    @blueprintmethod
    def cleanup_aspiration(self, event_data_tracker:'EventDataTracker') -> 'None':
        for objective in self.objectives:
            objective.cleanup_objective(event_data_tracker, self)

    @blueprintmethod
    def unregister_callbacks(self) -> 'None':
        tests = [objective.objective_test for objective in self.objectives]
        services.get_event_manager().unregister_tests(self, tests)

    @blueprintmethod
    def apply_on_complete_loot_actions(self, sim_info:'SimInfo') -> 'None':
        pass

    @constproperty
    def update_on_load():
        return True

class Aspiration(AspirationBasic):
    INSTANCE_TUNABLES = {'display_name': sims4.localization.TunableLocalizedString(description="""
            Display name for this aspiration
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'descriptive_text': sims4.localization.TunableLocalizedString(description="""
            Description for this aspiration
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'is_child_aspiration': sims4.tuning.tunable.Tunable(description="""
            This tuning is DEPRECATED, use aspiration_valid_age_type instead. 
            If checked then this aspiration can only be completed by a child
            Sim and will not be considered complete even if all of the
            Objectives are complete as a non-child.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.DEPRECATED), 'is_teen_aspiration': sims4.tuning.tunable.Tunable(description="""
            This tuning is DEPRECATED, use aspiration_valid_age_type instead. 
            If checked then this aspiration can only be completed by a teen
            Sim and will not be considered complete even if all of the
            Objectives are complete as a non-teen.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.DEPRECATED), 'aspiration_valid_age_type': TunableEnumEntry(description="""
            Valid age type for this aspiration. For example, if CHILD_ONLY is selected, 
            this aspiration can only be completed by a child and sim will not be considered complete 
            even if all of the objectives are completed as a non-child.
            Note: Teen can complete both teen and YAE aspiration but YAE can not complete teen aspiration.
            TODDLER_ONLY aspiration will not shown in UI as toddlers can not select their aspirations. 
            """, tunable_type=AspirationValidAgeType, default=AspirationValidAgeType.INVALID, invalid_enums=(AspirationValidAgeType.INVALID,), export_modes=sims4.tuning.tunable_base.ExportModes.All, binary_type=sims4.tuning.tunable_base.EnumBinaryExportType.EnumUint32, tuning_group=GroupNames.SPECIAL_CASES), 'reward': sims4.tuning.tunable.TunableReference(description="""
            The reward given when this Aspiration is completed.
            """, manager=services.get_instance_manager(sims4.resources.Types.REWARD), allow_none=True, tuning_group=GroupNames.REWARDS), 'on_complete_loot_actions': sims4.tuning.tunable.TunableList(description="""
           List of loots operations that will be awarded when this aspiration
           completes.
           """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), tuning_group=GroupNames.REWARDS)}

    @constproperty
    def aspiration_type():
        return AspriationType.FULL_ASPIRATION

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        for objective in self.objectives:
            pass
        if self.is_child_aspiration and self.aspiration_valid_age_type != AspirationValidAgeType.CHILD_ONLY:
            logger.error('Tunable is_child_aspiration is deprecated, please make sure to update aspiration_valid_age_type to CHILD_ONLY for tuning {}', self)
        if self.is_teen_aspiration and self.aspiration_valid_age_type != AspirationValidAgeType.TEEN_ONLY:
            logger.error('Tunable is_teen_aspiration is deprecated, please make sure to update aspiration_valid_age_type to TEEN for tuning {}', self)
        logger.debug('Loading asset: {0}', self)

    @blueprintmethod
    def apply_on_complete_loot_actions(self, sim_info:'SimInfo') -> 'None':
        resolver = SingleSimResolver(sim_info)
        for loot_action in self.on_complete_loot_actions:
            loot_action.apply_to_resolver(resolver)

    @blueprintmethod
    def is_valid_for_sim(self, sim_info:'SimInfo') -> 'bool':
        return sim_info.age & self.aspiration_valid_age_type

class AspirationSimInfoPanel(AspirationBasic):
    INSTANCE_TUNABLES = {'display_name': sims4.localization.TunableLocalizedString(description="""
            Display name for this aspiration.
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'descriptive_text': sims4.localization.TunableLocalizedString(description="""
            Description for this aspiration.
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'category': sims4.tuning.tunable.TunableReference(description="""
            The category that this Sim Info Panel Aspiration goes into within
            the Sim Info Panel.
            """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION_CATEGORY), export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI)}

    @constproperty
    def aspiration_type():
        return AspriationType.SIM_INFO_PANEL

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        for objective in self.objectives:
            pass

lock_instance_tunables(AspirationSimInfoPanel, do_not_register_events_on_load=False)

class AspirationNotification(AspirationBasic):
    INSTANCE_TUNABLES = {'objectives': sims4.tuning.tunable.TunableList(description="""
            A list of all of the Objectives that will be tracked in order for
            this Milestone to be completed.  Using the Objective Completion Type
            we will determine the action number of Objectives that need to be
            completed.
            """, tunable=sims4.tuning.tunable.TunableReference(description="""
                An Objective that is one of the requirements for this Milestone
                to be completed.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECTIVE)), tuning_group=GroupNames.CORE), 'notification': UiDialogNotification.TunableFactory(description="""
            A TNS that will appear when this Aspiration is completed.
            """, tuning_group=GroupNames.UI)}

    @constproperty
    def aspiration_type():
        return AspriationType.NOTIFICATION

lock_instance_tunables(AspirationNotification, do_not_register_events_on_load=False)
AspirationCareerDisplayMixin = get_display_mixin(use_string_tokens=True, has_description=True, has_icon=True, has_tooltip=True, for_tuning_blueprint=True)

class AspirationCareer(AspirationCareerDisplayMixin, AspirationBasic):

    def reward(self, *args, **kwargs):
        pass

    @constproperty
    def aspiration_type():
        return AspriationType.CAREER

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'bool':
        for objective in self.objectives:
            pass

lock_instance_tunables(AspirationCareer, do_not_register_events_on_load=True)

class AspirationAssignment(AspirationBasic):

    def reward(self, *args, **kwargs):
        pass

    @blueprintmethod
    def satisfy_assignment(self, sim_info:'SimInfo') -> 'None':
        current_career = sim_info.career_tracker.get_on_assignment_career()
        if current_career is None:
            return
        if self not in current_career.active_assignments:
            return
        current_career.handle_assignment_loot()

    @blueprintmethod
    def send_assignment_update(self, sim_info:'SimInfo') -> 'None':
        current_career = sim_info.career_tracker.get_on_assignment_career()
        if current_career is None:
            return
        if self not in current_career.active_assignments:
            return
        current_career.resend_at_work_info()
        current_career.send_assignment_update(assignment=self)

    @constproperty
    def aspiration_type():
        return AspriationType.ASSIGNMENT

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        for objective in self.objectives:
            pass

lock_instance_tunables(AspirationAssignment, do_not_register_events_on_load=True)

class AspirationGig(AspirationBasic):

    def reward(self, *args, **kwargs):
        pass

    @blueprintmethod
    def satisfy_assignment(self, sim_info:'SimInfo') -> 'None':
        for career in sim_info.career_tracker:
            career.gig_aspiration_completed(self)

    @blueprintmethod
    def send_assignment_update(self, sim_info:'SimInfo') -> 'None':
        pass

    @constproperty
    def aspiration_type():
        return AspriationType.GIG

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        for objective in self.objectives:
            pass

lock_instance_tunables(AspirationGig, do_not_register_events_on_load=True)

class AspirationFamilialTrigger(AspirationBasic):
    INSTANCE_TUNABLES = {'objectives': sims4.tuning.tunable.TunableList(description="""
            A list of all of the Objectives that will be tracked in order for
            this Milestone to be completed.  Using the Objective Completion Type
            we will determine the action number of Objectives that need to be
            completed.
            """, tunable=sims4.tuning.tunable.TunableReference(description="""
                An Objective that is one of the requirements for this Milestone
                to be completed.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECTIVE)), tuning_group=GroupNames.CORE), 'target_family_relationships': TunableSet(description="""
            The genetic relationships that will be notified when this
            Aspiration is completed.
            """, tunable=TunableEnumEntry(description="""
                A genetic relationship that will be notified when this
                Aspiraiton is completed.
                """, tunable_type=RelationshipType, default=RelationshipType.PARENT), tuning_group=GroupNames.CORE)}

    @constproperty
    def aspiration_type():
        return AspriationType.FAMILIAL

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        for objective in self.objectives:
            pass

lock_instance_tunables(AspirationFamilialTrigger, do_not_register_events_on_load=False)

class AspirationCategory(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION_CATEGORY)):
    INSTANCE_TUNABLES = {'display_text': sims4.localization.TunableLocalizedString(description="""
            The Aspiration Category's name within the UI.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'ui_sort_order': sims4.tuning.tunable.Tunable(description="""
            Order in which this category is sorted against other categories in
            the UI.  If two categories share the same sort order, undefined
            behavior will ensue.
            """, tunable_type=int, default=0, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'icon': sims4.tuning.tunable.TunableResourceKey(description="""
            The icon to be displayed in the panel view.
            """, default=None, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'is_sim_info_panel': sims4.tuning.tunable.Tunable(description="""
            If checked then this Category will be marked for the Sim Info panel
            rather than for the Aspiration panel.
            """, tunable_type=bool, default=False, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'used_by_packs': sims4.tuning.tunable.TunableEnumSet(description="""
            Optional set of packs which utilize this category.  Used for
            excluding categories from the UI if their tuning resides in base
            game. (It is preferred to place category tuning in the appropriate
            pack, if possible.)
            """, enum_type=sims4.common.Pack, enum_default=sims4.common.Pack.BASE_GAME, export_modes=sims4.tuning.tunable_base.ExportModes.ClientBinary, tuning_group=GroupNames.UI)}

class AspirationTrackLevels(enum.Int):
    LEVEL_1 = 1
    LEVEL_2 = 2
    LEVEL_3 = 3
    LEVEL_4 = 4
    LEVEL_5 = 5
    LEVEL_6 = 6

TRACK_LEVEL_MAX = 6

class TunableHiddenTrackTestVariant(sims4.tuning.tunable.TunableVariant):

    def __init__(self, description='A tunable test supporting hidden aspiration testing', **kwargs):
        super().__init__(is_live_event_active=server.online_tests.IsLiveEventActive.TunableFactory(), description=description, **kwargs)

class AspirationTrack(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION_TRACK)):
    INSTANCE_TUNABLES = {'display_text': sims4.localization.TunableLocalizedString(description="""
            The Aspiration Track's name.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'description_text': sims4.localization.TunableLocalizedString(description="""
            The Aspiration Track's description.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'icon': sims4.tuning.tunable.TunableResourceKey(description="""
            The Aspiration Track's icon.
            """, default=None, resource_types=sims4.resources.CompoundTypes.IMAGE, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'icon_high_res': sims4.tuning.tunable.TunableResourceKey(description="""
            The icon to be displayed in aspiration track selection.
            The Aspiration Track's icon for display when selecting a track.
            """, default=None, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'category': sims4.tuning.tunable.TunableReference(description="""
            The Aspiration Category that this Aspiration Track is a part of.
            """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION_CATEGORY), export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'primary_trait': sims4.tuning.tunable.TunableReference(description="""
            A trait that is given to Sims if this is the Aspiration Track that
            was selected for the Sim when they exited CAS for the first time or
            is the initial Aspiration Track selected when the Sim ages up from
            a child. 
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), export_modes=sims4.tuning.tunable_base.ExportModes.All, allow_none=True, tuning_group=GroupNames.CORE), 'aspirations': sims4.tuning.tunable.TunableMapping(description="""
            A mapping between the Aspiration Track Level and the Aspiration
            to be completed.  The Aspirations will need to be completed in
            order and upon the final one being complete will have this
            Aspiration Track be considered complete.
            """, key_type=TunableEnumEntry(description="""
                The Level within the Aspiration Track that this Aspiration
                lives.
                """, tunable_type=AspirationTrackLevels, default=AspirationTrackLevels.LEVEL_1), value_type=sims4.tuning.tunable.TunableReference(description="""
                The Aspiration within the track that is associated with this
                level.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('Aspiration', 'AspirationUnfinishedBusiness'), reload_dependent=True), tuple_name='AspirationsMappingTuple', minlength=1, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.CORE), 'reward': sims4.tuning.tunable.TunableReference(description="""
            The rewards that are given when a Sim completes this Aspiration
            Track.
            """, manager=services.get_instance_manager(sims4.resources.Types.REWARD), export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.REWARDS), 'notification': UiDialogNotification.TunableFactory(description="""
            A TNS that will be displayed with the Aspiration Track is
            completed.
            """, locked_args={'text_tokens': DEFAULT, 'icon': None, 'primary_icon_response': UiDialogResponse(text=None, ui_request=UiDialogResponse.UiDialogUiRequest.SHOW_ASPIRATION_SELECTOR), 'secondary_icon': None}, tuning_group=GroupNames.UI), 'mood_asm_param': sims4.tuning.tunable.Tunable(description="""
            The asm parameter for Sim's mood for use with CAS ASM state
            machine, driven by selection of this AspirationTrack, i.e. when a
            player selects the a romantic aspiration track, the Flirty ASM is
            given to the state machine to play. The name tuned here must match
            the animation state name parameter expected in Swing.
            """, tunable_type=str, default=None, source_query=SourceQueries.SwingEnumNamePattern.format('mood'), export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'is_hidden_unlockable': sims4.tuning.tunable.Tunable(description="""
            If True, this track will be initially hidden until unlocked
            during gameplay.
            Note: It will never be able to be selected in CAS, even
            if it has been unlocked.
            """, tunable_type=bool, default=False, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'override_traits': sims4.tuning.tunable.TunableSet(description="""
            Traits that are applied to the sim when they select this
            aspiration. Overrides any traits that are on the sim when the
            aspiration is selected. This is used for FTUE aspirations.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True), export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.SPECIAL_CASES), 'whim_set': OptionalTunable(description="""
            If enabled then this Aspiration Track will give a Whim Set when it
            is active.
            """, tunable=TunableReference(description="""
                A Whim Set that is active when this Aspiration Track is active.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('ObjectivelessWhimSet',)), tuning_group=GroupNames.CORE), 'is_hidden_unlocked_tests': sims4.tuning.tunable.TunableList(description="""
            All tests must pass for this track to remain
            unlocked on load.  This does NOT unlock it.
            
            Uses GlobalResolver
            """, tunable=TunableHiddenTrackTestVariant(), tuning_group=GroupNames.SPECIAL_CASES), 'provided_traits': sims4.tuning.tunable.TunableSet(description="""
            These traits are added to the sim whenever this aspiration track is set as the sim's
            primary aspiration. They will be removed when the this aspiration track is no longer 
            the sim's primary aspiration.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True), tuning_group=GroupNames.SPECIAL_CASES)}
    _sorted_aspirations = None

    @classmethod
    def get_aspirations(cls):
        return cls._sorted_aspirations

    @classmethod
    def get_next_aspriation(cls, current_aspiration):
        next_aspiration_level = None
        current_aspiration_guid = current_aspiration.guid64
        for (level, track_aspiration) in cls.aspirations.items():
            if track_aspiration.guid64 == current_aspiration_guid:
                next_aspiration_level = int(level) + 1
                break
        if next_aspiration_level in cls.aspirations:
            return cls.aspirations[next_aspiration_level]

    @classmethod
    def is_available(cls):
        if not cls.is_hidden_unlockable:
            return True
        resolver = GlobalResolver()
        for test in cls.is_hidden_unlocked_tests:
            if not resolver(test):
                return False
        return True

    @classmethod
    def is_valid_for_sim(cls, sim_info):
        return cls._sorted_aspirations[0][1].is_valid_for_sim(sim_info)

    @classmethod
    def _tuning_loaded_callback(cls):
        cls._sorted_aspirations = tuple(sorted(cls.aspirations.items()))

    @classmethod
    def _verify_tuning_callback(cls):
        aspiration_list = cls.aspirations.values()
        aspiration_set = set(aspiration_list)
        if len(aspiration_set) != len(aspiration_list):
            logger.error('{} Aspiration Track has repeating aspiration values in the aspiration map.', cls, owner='ddriscoll')

class AspirationUnfinishedBusiness(AspirationBasic):

    @constproperty
    def aspiration_type() -> 'enum.Int':
        return AspriationType.UNFINISHED_BUSINESS

    @blueprintmethod
    def objective_completion_count(self) -> 'int':
        return -1

lock_instance_tunables(AspirationUnfinishedBusiness, objective_completion_type=None, can_complete_without_objectives=False)
