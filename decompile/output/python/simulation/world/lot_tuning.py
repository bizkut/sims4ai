# Decompiled with unpyc3
import collections
import math
from audio.primitive import TunablePlayAudio
from event_testing.resolver import SingleObjectResolver
from event_testing.tests import TunableTestSet
from interactions import ParticipantType
from objects.components.state_references import TunableStateValueReference
from objects.components.types import VEHICLE_COMPONENT
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableMapping, TunableLotDescription, TunableRegionDescription, TunableWorldDescription, TunableReference, TunableList, TunableFactory, TunableTuple, TunableVariant, Tunable, OptionalTunable, TunablePackSafeReference
import event_testing.state_tests
import objects.object_tests
import services
import sims4.log
logger = sims4.log.Logger('LotTuning')

class LotTuning(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.LOT_TUNING)):
    INSTANCE_TUNABLES = {'walkby': TunableReference(manager=services.get_instance_manager(sims4.resources.Types.WALK_BY), class_restrictions=('WalkbyTuning',), allow_none=True), 'walkby_schedule': TunableReference(manager=services.get_instance_manager(sims4.resources.Types.WALK_BY), class_restrictions=('SchedulingWalkbyDirector',), allow_none=True), 'audio_sting': OptionalTunable(description="""
                If enabled then the specified audio sting will play at the end
                of the camera lerp when the lot is loaded.
                """, tunable=TunablePlayAudio(description="""
                    The sound to play at the end of the camera lerp when the
                    lot is loaded.
                    """)), 'travel_audio_sting': OptionalTunable(description="""
                If enabled then the specified audio sting will play at the end
                of the camera lerp after a travel.  If disabled, 'Audio Sting'
                will play instead if it is enabled.
                """, tunable=TunablePlayAudio(description="""
                    The sound to play at when entering the lot after a travel.
                    """)), 'track_premade_status': Tunable(description="""
            If enabled, the lot will be flagged as no longer premade when the
            player enters buildbuy on the lot or drops items/lots/rooms from
            the gallery. Otherwise, the lot is still considered premade.
            If disabled, the game won't care if this lot is premade or not.
            
            For example, the retail lots that were shipped with EP01 will track
            the premade status so we know if objects should automatically be
            set for sale.
            """, tunable_type=bool, default=False)}

class LotTuningMaps:
    LOT_TO_LOTTUNING_MAP = TunableMapping(description="""
            Mapping of Lot Description ID to lot tuning. This is a reference to 
            a specific lot in one of our regions. e.g. Goth's mansion lot.
            """, key_name='Lot Description ID', key_type=TunableLotDescription(pack_safe=True), value_name='Lot Tuning', value_type=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.LOT_TUNING), class_restrictions=('LotTuning',)))
    STREET_TO_LOTTUNING_MAP = TunableMapping(description="""
            Mapping of Street Description ID to lot tuning. Street and world
            are analogous terms. e.g. suburbs street in Garden District.
            
            This represents the tuning for all lots within this street that does
            not have a specific LotTuning specified for itself in the 
            LOT_TO_LOTTUNING_MAP.
            """, key_name='Street Description ID', key_type=TunableWorldDescription(pack_safe=True), value_name='Lot Tuning', value_type=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.LOT_TUNING), class_restrictions=('LotTuning',)))
    REGION_TO_LOTTUNING_MAP = TunableMapping(description="""
            Mapping of Region Description ID to spawner tuning. Region and 
            neighborhood are analogous terms. e.g. Garden District.
            
            This represents the tuning for all lots in the region that does
            not have a specific LotTuning specified for itself in either the 
            LOT_TO_LOTTUNING_MAP or via STREET_TO_LOTTUNING_MAP.
            """, key_name='Region Description ID', key_type=TunableRegionDescription(pack_safe=True), value_name='Lot Tuning', value_type=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.LOT_TUNING), class_restrictions=('LotTuning',)))

    @classmethod
    def get_lot_tuning(cls):
        current_zone = services.current_zone()
        lot = current_zone.lot
        if lot is None:
            logger.warn('Attempting to get LotTuning when the current zone does not have a lot.', owner='manus')
            return
        (world_description_id, lot_description_id) = services.get_world_and_lot_description_id_from_zone_id(current_zone.id)
        lot_tuning = cls.LOT_TO_LOTTUNING_MAP.get(lot_description_id)
        if lot_tuning is not None:
            return lot_tuning
        lot_tuning = cls.STREET_TO_LOTTUNING_MAP.get(world_description_id, None)
        if lot_tuning is not None:
            return lot_tuning
        neighborhood_id = current_zone.neighborhood_id
        if neighborhood_id == 0:
            logger.warn('Attempting to get LotTuning when the current zone does not have a neighborhood.', owner='manus')
            return
        neighborhood_proto_buff = services.get_persistence_service().get_neighborhood_proto_buff(neighborhood_id)
        region_id = neighborhood_proto_buff.region_id
        lot_tuning = cls.REGION_TO_LOTTUNING_MAP.get(region_id, None)
        return lot_tuning

class AllItems(TunableFactory):

    @staticmethod
    def factory(_):
        return sims4.math.POS_INFINITY

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(description="""
                Process all of the objects on the lot.
                """)

class StatisticValue(TunableFactory):

    @staticmethod
    def factory(lot, statistic):
        statistic_value = lot.get_stat_value(statistic)
        if statistic_value is None:
            return 0
        return math.floor(statistic_value)

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(statistic=TunableReference(description="""
                The statistic on the lot that will be used to determine the
                number of objects to process.
                If the statistic is not found then the number 0 is used instead.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), description="""
                Return the value of a statistic on the lot.  If the statistic
                is not found then the number 0 is used instead.
                """)

class StatisticDifference(TunableFactory):

    @staticmethod
    def factory(lot, statistic_1, statistic_2):
        statistic_1_value = lot.get_stat_value(statistic_1)
        if statistic_1_value is None:
            statistic_1_value = 0
        statistic_2_value = lot.get_stat_value(statistic_2)
        if statistic_2_value is None:
            statistic_2_value = 0
        return math.floor(abs(statistic_1_value - statistic_2_value))

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(statistic_1=TunableReference(description="""
                The first statistic that will be used with the second statistic
                in order to discover the number of objects on the lot to
                process.
                
                If the statistic is not found then the number 0 is use instead.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), statistic_2=TunableReference(description="""
                The second statistic that will be used with the first statistic
                in order to discover the number of objects on the lot to
                process.
                
                If the statistic is not found then the number 0 is use instead.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), description="""
                Return the difference between two different statistics and use
                that as the amount of objects to process.
                If the statistics cannot be found the value 0 is used instead.
                """)

class SetState(TunableFactory):

    @staticmethod
    def factory(obj, _, state):
        if obj.state_component and obj.has_state(state.state):
            obj.set_state(state.state, state, immediate=True)

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(state=TunableStateValueReference(description="""
                An state that we want to set the object to.
                """), description="""
                Change the state of an object to the tuned state.
                """)

class DestroyObject(TunableFactory):

    @staticmethod
    def factory(obj, _):
        GlobalLotTuningAndCleanup.objects_to_destroy.add(obj)

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(description="""
                Destroy the object.
                """)

class CleanupVehicle(TunableFactory):

    @staticmethod
    def factory(obj, _):
        vehicle_component = obj.get_component(VEHICLE_COMPONENT)
        household_owner_id = obj.get_household_owner_id()
        if vehicle_component is not None and (household_owner_id is None or household_owner_id == 0) and not obj.interaction_refs:
            GlobalLotTuningAndCleanup.objects_to_destroy.add(obj)

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(*args, description="""
            Cleanup a vehicle that isn't being used by destroying it.
            """, **kwargs)

class ConstantAmount(TunableFactory):

    @staticmethod
    def factory(_, amount):
        return amount

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(amount=Tunable(description="""
                A constant amount to change the statistic by.
                """, tunable_type=float, default=0.0), description="""
                A constant amount.
                """)

class StatisticBased(TunableFactory):

    @staticmethod
    def factory(lot, statistic, multiplier):
        statistic_value = lot.get_stat_value(statistic)
        if statistic_value is None:
            return 0
        return statistic_value*multiplier

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(statistic=TunableReference(description="""
                A statistic on the lot who's value will be used as the amount
                to modify a statistic.
                If no value is found the number 0 is used.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), multiplier=Tunable(description="""
                A multiplier on the statistic value of the statistic on the lot.
                """, tunable_type=float, default=1.0), description="""
                An amount that is based on the statistic value of a statistic
                on the lot.
                """)

class StatisticChange(TunableFactory):

    @staticmethod
    def factory(obj, lot, statistic, amount):
        obj.add_statistic_component()
        stat_instance = obj.get_stat_instance(statistic)
        if stat_instance is None:
            return
        stat_change = amount(lot)
        stat_instance.add_value(stat_change)

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(statistic=TunableReference(description="""
                The statistic to be changed on the object.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), amount=TunableVariant(constant=ConstantAmount(), statistic_based=StatisticBased(), description="""
                The amount to modify the statistic by.
                """), description="""
                Modify the statistic value of an object.
                """)

class GlobalLotTuningAndCleanup:
    OBJECT_COUNT_TUNING = TunableMapping(description="""
        Mapping between statistic and a set of tests that are run over the
        objects on the lot on save.  The value of the statistic is set to the
        number of objects that pass the tests.
        """, key_type=TunableReference(description="""
            The statistic on the lot that will be set the value of the number
            of objects that pass the test set that it is mapped to.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), pack_safe=True), value_type=TunableTestSet(description="""
            Test set that will be run on all objects on the lot to determine
            what the value of the key statistic should be set to.
            """))
    SET_STATISTIC_TUNING = TunableList(description="""
        A list of statistics and values that they will be set to on the lot
        while saving it when the lot was running.
        
        These values are set before counting by tests on objects.
        """, tunable=TunableTuple(statistic=TunableReference(description="""
                The statistic that will have its value set.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), amount=Tunable(description="""
                The value that the statistic will be set to.
                """, tunable_type=float, default=0.0)))
    OBJECT_CLEANUP_TUNING = TunableList(description="""
        A list of actions to take when spinning up a zone in order to fix it
        up based on statistic values that the lot has.
        """, tunable=TunableTuple(count=TunableVariant(all_items=AllItems(), statistic_value=StatisticValue(), statistic_difference=StatisticDifference(), default='all_items', description="""
                    The maximum number of items that will have the action run
                    on them. 
                """), possible_actions=TunableList(description="""
                The different possible actions that can be taken on objects on
                the lot if tests pass.
                """, tunable=TunableTuple(actions=TunableList(description="""
                        A group of actions to be taken on the object.
                        """, tunable=TunableVariant(set_state=SetState(), destroy_object=DestroyObject(), statistic_change=StatisticChange(), cleanup_vehicle=CleanupVehicle(), default='set_state', description="""
                                The actual action that will be performed on the
                                object if test passes.
                            """)), tests=TunableTestSet(description="""
                        Tests that if they pass the object will be under
                        consideration for this action being done on them.
                        """)))))
    objects_to_destroy = None
    _count_tuning_optimizer = None

    @classmethod
    def _get_stat_count_optimizer(cls):
        if cls._count_tuning_optimizer is None:
            cls._count_tuning_optimizer = ObjectCountTuningOptimizer(cls.OBJECT_COUNT_TUNING)
        return cls._count_tuning_optimizer

    @classmethod
    def calculate_object_quantity_statistic_values(cls, lot):
        for set_statatistic in cls.SET_STATISTIC_TUNING:
            lot.set_stat_value(set_statatistic.statistic, set_statatistic.amount)
        new_statistic_values = collections.defaultdict(int)
        stat_counter = cls._get_stat_count_optimizer()
        for obj in services.object_manager().values():
            if obj.is_sim:
                continue
            if not obj.is_on_active_lot():
                continue
            stat_counter.increment_statistics(obj, new_statistic_values)
        for (statistic, value) in new_statistic_values.items():
            lot.set_stat_value(statistic, value)

    @classmethod
    def cleanup_objects(cls, lot=None):
        if lot is None:
            logger.error('Lot is None when trying to run lot cleanup.', owner='jjacobson')
            return
        cls.objects_to_destroy = set()
        for cleanup in GlobalLotTuningAndCleanup.OBJECT_CLEANUP_TUNING:
            items_to_cleanup = cleanup.count(lot)
            if items_to_cleanup == 0:
                continue
            items_cleaned_up = 0
            for obj in services.object_manager().values():
                if items_cleaned_up >= items_to_cleanup:
                    break
                if obj.is_sim:
                    continue
                resolver = SingleObjectResolver(obj)
                run_action = False
                for possible_action in cleanup.possible_actions:
                    if possible_action.tests.run_tests(resolver):
                        for action in possible_action.actions:
                            action(obj, lot)
                            run_action = True
                if run_action:
                    items_cleaned_up += 1
        for obj in cls.objects_to_destroy:
            obj.destroy(source=lot, cause='Cleaning up the lot')
        cls.objects_to_destroy = None

class ObjectCountTuningOptimizer:

    def __init__(self, tuning):
        self._tag_to_test_mapping = None
        self._state_to_test_mapping = None
        self._relevant_tags = None
        self.analyze_tuning(tuning)

    def analyze_tuning(self, tuning):
        self._tag_to_test_mapping = collections.defaultdict(list)
        self._state_to_test_mapping = collections.defaultdict(list)
        self._relevant_tags = set()
        ObjectCriteriaTest = objects.object_tests.ObjectCriteriaTest
        StateTest = event_testing.state_tests.StateTest
        for (statistic, test_set) in tuning.items():
            for test_list in test_set:
                for test in test_list:
                    if isinstance(test, ObjectCriteriaTest):
                        subject_specific_tests = test.subject_specific_tests
                        if subject_specific_tests.subject_type == ObjectCriteriaTest.ALL_OBJECTS:
                            logger.error("Object count criteria test can not use type 'All Objects'")
                        elif subject_specific_tests.target != ParticipantType.Object:
                            logger.error('Object count criteria test must target ParticipantType.Object, not {}', subject_specific_tests.single_object.target)
                        elif not hasattr(test, 'identity_test'):
                            logger.error('Object count criteria test must have tags')
                        else:
                            identity_test_tags = test.identity_test.tag_set
                            for tag in identity_test_tags:
                                self._tag_to_test_mapping[tag].append((test_set, statistic))
                            self._relevant_tags.update(identity_test_tags)
                            if isinstance(test, StateTest):
                                if test.who != ParticipantType.Object:
                                    logger.error('Object count state test must target ParticipantType.Object, not {}', test.who)
                                elif test.fallback_behavior != StateTest.ALWAYS_FAIL:
                                    logger.error("Object count state test must use 'Always Fail'")
                                else:
                                    state = test.value.state
                                    self._state_to_test_mapping[state].append((test_set, statistic))
                                    logger.error('Object count tuning only supports tag-based object criteria tests and state tests, not {}', test)
                            else:
                                logger.error('Object count tuning only supports tag-based object criteria tests and state tests, not {}', test)
                    elif isinstance(test, StateTest):
                        if test.who != ParticipantType.Object:
                            logger.error('Object count state test must target ParticipantType.Object, not {}', test.who)
                        elif test.fallback_behavior != StateTest.ALWAYS_FAIL:
                            logger.error("Object count state test must use 'Always Fail'")
                        else:
                            state = test.value.state
                            self._state_to_test_mapping[state].append((test_set, statistic))
                            logger.error('Object count tuning only supports tag-based object criteria tests and state tests, not {}', test)
                    else:
                        logger.error('Object count tuning only supports tag-based object criteria tests and state tests, not {}', test)

    def increment_statistics(self, obj, statistic_values):
        tests_to_run = collections.defaultdict(TestSetStats)
        tags = {t for t in self._relevant_tags if obj.definition.has_build_buy_tag(t)}
        if tags:
            for tag in tags:
                test_list = self._tag_to_test_mapping[tag]
                for (test_set, statistic) in test_list:
                    test_set_stats = tests_to_run[id(test_set)]
                    test_set_stats.test_set = test_set
                    test_set_stats.stats.append(statistic)
        state_component = obj.state_component
        if state_component is not None:
            for (state, test_list) in self._state_to_test_mapping.items():
                if state_component.has_state(state):
                    for (test_set, statistic) in test_list:
                        test_set_stats = tests_to_run[id(test_set)]
                        test_set_stats.test_set = test_set
                        test_set_stats.stats.append(statistic)
        if not tests_to_run:
            return
        resolver = SingleObjectResolver(obj)
        incremented_statistics = set()
        for test_set_stats in tests_to_run.values():
            if test_set_stats.test_set.run_tests(resolver):
                for statistic in test_set_stats.stats:
                    if statistic not in incremented_statistics:
                        statistic_values[statistic] += 1
                        incremented_statistics.add(statistic)

class TestSetStats:
    __slots__ = ('test_set', 'stats')

    def __init__(self):
        self.test_set = None
        self.stats = []

