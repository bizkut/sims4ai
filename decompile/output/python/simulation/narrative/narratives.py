# Decompiled with unpyc3
from audio.primitive import TunablePlayAudio, play_tunable_audio
from distributor.rollback import ProtocolBufferRollback
from event_testing.resolver import GlobalResolver
from event_testing.tests import TunableTestSet
from narrative.narrative_enums import NarrativeGroup, NarrativeEvent, NarrativeSituationShiftType, NarrativeProgressionEvent
from narrative.narrative_environment_support import NarrativeEnvironmentOverride
from sims4.localization import TunableLocalizedString
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableEnumSet, TunableMapping, TunableEnumEntry, TunableReference, TunableTuple, OptionalTunable, TunableList, TunableInterval
from situations.situation_curve import SituationCurve
from ui.ui_dialog import UiDialogOk
from ui.ui_dialog_labeled_icons import TunableUiDialogVariant
from zone_tests import ZoneTest
import event_testing
import services
import sims4.resources

class SituationReplacementTestList(event_testing.tests.TestListLoadingMixin):
    DEFAULT_LIST = event_testing.tests.TestList()

    def __init__(self, description=None):
        if description is None:
            description = 'A list of tests.  All tests must succeed to pass the TestSet.'
        super().__init__(description=description, tunable=ZoneTest.TunableFactory(locked_args={'tooltip': None}))

class Narrative(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.NARRATIVE)):
    INSTANCE_TUNABLES = {'narrative_groups': TunableEnumSet(description="""
            A set of narrative groups this narrative is a member of.
            """, enum_type=NarrativeGroup, enum_default=NarrativeGroup.INVALID, invalid_enums=(NarrativeGroup.INVALID,)), 'narrative_links': TunableMapping(description="""
            A mapping of narrative event to the narrative that will trigger 
            when that narrative event triggers.
            """, key_type=TunableEnumEntry(description="""
                Event of interest.
                """, tunable_type=NarrativeEvent, default=NarrativeEvent.INVALID, invalid_enums=(NarrativeEvent.INVALID,)), value_type=TunableReference(description="""
                The narrative the respective event transitions to while
                this specific narrative is active. 
                """, manager=services.get_instance_manager(Types.NARRATIVE))), 'additional_situation_shifts': TunableMapping(description="""
            A mapping of situation shift type to the shift curve it provides.
            """, key_type=TunableEnumEntry(description="""
                Shift type.
                """, tunable_type=NarrativeSituationShiftType, default=NarrativeSituationShiftType.INVALID, invalid_enums=(NarrativeSituationShiftType.INVALID,)), value_type=SituationCurve.TunableFactory(description="""
                The situation schedule this adds to the situation scheduler
                if this shift type is opted into as an additional source.
                """, get_create_params={'user_facing': False})), 'situation_replacements': TunableMapping(description="""
            A mapping of situation to a tuple of situation and tests to apply.
            """, key_type=TunableReference(description="""
                A situation that is available for situation replacement.
                """, manager=services.get_instance_manager(Types.SITUATION)), value_type=TunableTuple(replacement=TunableReference(description="""
                    A situation that is available for situation replacement.
                    """, manager=services.get_instance_manager(Types.SITUATION)), replacement_tests=SituationReplacementTestList())), 'environment_override': OptionalTunable(description="""
            If tuned, this narrative can have some effect on world controls
            such as skyboxes, ambient sounds, and vfx.
            """, tunable=NarrativeEnvironmentOverride.TunableFactory()), 'introduction': OptionalTunable(description="""
            If enabled, an introduction dialog will be shown on the next zone
            load (which could be a save/load, travel, switch to another
            household, etc.) if the test passes.
            """, tunable=TunableTuple(dialog=UiDialogOk.TunableFactory(description="""
                    The dialog to show that introduces the narrative.
                    """), tests=TunableTestSet(description="""
                    The test set that must pass for the introduction to be
                    given. Only the global resolver is available.
                    Sample use: Must be in a specific region.
                    """))), 'dialog_on_activation': OptionalTunable(description="""
            If enabled, an introduction dialog will be shown when the narrative
            is activated, if the test passes.
            """, tunable=TunableTuple(dialog=TunableUiDialogVariant(description="""
                    The dialog to show when the narrative starts.
                    """), tests=TunableTestSet(description="""
                    The test set that must pass for the dialog to be
                    given. Only the global resolver is available.
                    Sample use: Must be in a specific region.
                    """))), 'audio_sting': OptionalTunable(description="""
            If enabled, play the specified audio sting when this narrative starts.
            """, tunable=TunablePlayAudio()), 'sim_info_loots': OptionalTunable(description="""
            Loots that will be given to all sim_infos when this narrative starts.
            """, tunable=TunableTuple(loots=TunableList(tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), save_lock_tooltip=TunableLocalizedString(description="""
                    The tooltip/message to show on the save lock tooltip while
                    the loots are processing.
                    """))), 'narrative_threshold_links': TunableMapping(description="""
            A mapping between the event listener to a narrative link
            that will be activated if progress of that event type hits 
            the tuned threshold.          
            
            For example, if this narrative has the following narrative threshold
            link:
            
            {
            key type: GoldilocksListener
            value_type:
              Interval: -10, 10
              below_link: TooCold_Goldilocks
              above_link: TooHot_Goldilocks
            }
            
            ... any Narrative Progression Loot tagged with the GoldilocksListener
            event will increment this instance's narrative_progression_value. If
            it ever goes above 10 or below -10, the corresponding narrative is
            activated and this narrative will complete.
            
            NOTE: All active narratives' progression values begin at 0.   
            """, key_type=TunableEnumEntry(description="""
                The progression event that triggers the narrative transition
                if a threshold is met.
                """, tunable_type=NarrativeProgressionEvent, default=NarrativeProgressionEvent.INVALID, invalid_enums=(NarrativeProgressionEvent.INVALID,)), value_type=TunableTuple(interval=TunableInterval(description="""
                    The interval defines the upper and lower bound of the
                    narrative thresholds. If any of the thresholds are crossed,
                    the corresponding narrative is activated.
                    """, tunable_type=int, default_lower=-50, default_upper=50), below_link=OptionalTunable(description="""
                    The narrative that is activated if the lower threshold is
                    passed.
                    """, tunable=TunableReference(manager=services.get_instance_manager(Types.NARRATIVE))), above_link=OptionalTunable(description="""
                    The narrative that is activated if the upper threshold is
                    passed.
                    """, tunable=TunableReference(manager=services.get_instance_manager(Types.NARRATIVE))))), 'narrative_layers': TunableMapping(description="""
            A mapping between streets and the layers that should be loaded on that
            street layer when this narrative is active.
            """, key_type=TunableReference(description="""
                The street that this layer is going to be on.
                """, manager=services.get_instance_manager(Types.STREET)), value_type=TunableList(description="""
                A list of conditional layers that will be loaded on the street
                when this narrative is active.
                """, tunable=TunableReference(description="""
                    A conditional layer to be loaded.
                    """, manager=services.get_instance_manager(Types.CONDITIONAL_LAYER))))}

    def __init__(self):
        self._introduction_shown = False
        self._should_suppress_travel_sting = False
        self._narrative_progression = {}
        for event in self.narrative_threshold_links.keys():
            self._narrative_progression[event] = 0

    def save(self, msg):
        msg.narrative_id = self.guid64
        msg.introduction_shown = self._introduction_shown
        for (event, progression) in self._narrative_progression.items():
            with ProtocolBufferRollback(msg.narrative_progression_entries) as progression_msg:
                progression_msg.event = event
                progression_msg.progression = progression

    def load(self, msg):
        self._introduction_shown = msg.introduction_shown
        for narrative_progression_data in msg.narrative_progression_entries:
            self._narrative_progression[narrative_progression_data.event] = narrative_progression_data.progression

    def on_zone_load(self):
        self._should_suppress_travel_sting = False
        if self.introduction is not None:
            if not self._introduction_shown:
                resolver = GlobalResolver()
                if self.introduction.tests.run_tests(resolver):
                    dialog = self.introduction.dialog(None, resolver=resolver)
                    dialog.show_dialog()
                    self._introduction_shown = True
                    self._should_suppress_travel_sting = self.introduction.dialog.audio_sting is not None

    @property
    def should_suppress_travel_sting(self):
        return self._should_suppress_travel_sting

    def start(self):
        if self.dialog_on_activation is not None:
            resolver = GlobalResolver()
            if self.dialog_on_activation.tests.run_tests(resolver):
                dialog = self.dialog_on_activation.dialog(None, resolver=resolver)
                dialog.show_dialog()
        if self.audio_sting is not None:
            play_tunable_audio(self.audio_sting)
        if self.sim_info_loots is not None:
            services.narrative_service().add_sliced_sim_info_loots(self.sim_info_loots.loots, self.sim_info_loots.save_lock_tooltip)

    def apply_progression_for_event(self, event, amount):
        if event not in self.narrative_threshold_links:
            return ()
        self._narrative_progression[event] += amount
        new_amount = self._narrative_progression[event]
        link_data = self.narrative_threshold_links[event]
        if new_amount in link_data.interval:
            return ()
        if new_amount < link_data.interval.lower_bound and link_data.below_link is not None:
            return (link_data.below_link,)
        elif link_data.above_link is not None:
            return (link_data.above_link,)
        return ()

    def get_progression_stat(self, event):
        return self._narrative_progression.get(event)

