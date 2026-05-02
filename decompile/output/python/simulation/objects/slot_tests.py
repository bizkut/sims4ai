# Decompiled with unpyc3
import services
from event_testing.results import TestResult
from caches import cached_test
from interactions import ParticipantType
from objects.object_factories import ObjectTypeFactory, ObjectTagFactory
from objects.slots import RuntimeSlot
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableVariant, Tunable, TunableTuple, TunableSingletonFactory, TunableList, OptionalTunable, TunableReference
import event_testing.test_base
import sims4.log
import singletons
logger = sims4.log.Logger('Tests')

class SlotTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    TEST_EMPTY_SLOT = 1
    TEST_USED_SLOT = 2
    TEST_HAS_SLOT_TYPE = 3
    FACTORY_TUNABLES = {'description': 'Verify slot status.  This test will only apply for single entity participants', 'participant': TunableEnumEntry(description="""
            The subject of this situation data test.""", tunable_type=ParticipantType, default=ParticipantType.Object), 'child_slot': TunableVariant(description=""" 
            The slot on the participant to be tested. 
            """, by_name=Tunable(description=""" 
                The exact name of a slot on the participant to be tested.
                """, tunable_type=str, default='_ctnm_'), by_reference=TunableReference(description=""" 
                A particular slot type to be tested.
                """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE), class_restrictions=('SlotType',)), default='by_reference'), 'slot_test_type': TunableVariant(description="""
            Type of slot test to run on target subject.
            """, has_empty_slot=TunableTuple(description="""
                Verify the slot exists on the participant and it's unoccupied
                """, check_all_slots=Tunable(description="""
                    Check this if you want to check that all the slots of the 
                    subject are empty.
                    """, tunable_type=bool, default=False), locked_args={'test_type': TEST_EMPTY_SLOT}), has_used_slot=TunableTuple(description="""
                Verify if any slot of the child slot type is currently occupied
                """, check_all_slots=Tunable(description="""
                    Check this if you want to check that all the slots of the 
                    subject are used.
                    """, tunable_type=bool, default=False), object_type=OptionalTunable(description="""
                    If enabled one of the children in the used slot must be of
                    a certain kind of object. This test can be done by 
                    definition id or object tags.
                    """, tunable=TunableVariant(description="""
                        If set to definition id then at least one of the child
                        objects must pass the definition test specified.
                        
                        If set to object tags then at least one of the child
                        objects must pass the object tag test specified. 
                        """, definition_id=ObjectTypeFactory.TunableFactory(), object_tags=ObjectTagFactory.TunableFactory())), locked_args={'test_type': TEST_USED_SLOT}), has_slot_type=TunableTuple(description="""
                Verify if the child slot type is of the tuned slot type,
                """, locked_args={'test_type': TEST_HAS_SLOT_TYPE}), default='has_empty_slot'), 'slot_count_required': Tunable(description="""
            Minimum number of slots that must pass test 
            only valid for reference slots And not if all are required to pass
            """, tunable_type=int, default=1), 'check_part_owner': Tunable(description="""
            If enabled and target of tests is a part, the test will be run
            on the part owner instead.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'test_targets': self.participant}

    @cached_test
    def __call__(self, test_targets=()):
        for target in test_targets:
            if target.is_sim:
                continue
            if self.check_part_owner and target.is_part:
                target = target.part_owner
            valid_count = 0
            if self.slot_test_type.test_type == self.TEST_EMPTY_SLOT:
                if isinstance(self.child_slot, str):
                    runtime_slot = RuntimeSlot(target, sims4.hash_util.hash32(self.child_slot), singletons.EMPTY_SET, False)
                    if runtime_slot is not None and runtime_slot.empty:
                        return TestResult.TRUE
                elif self.slot_test_type.check_all_slots:
                    if all(runtime_slot.empty for runtime_slot in target.get_runtime_slots_gen(slot_types={self.child_slot}, bone_name_hash=None)):
                        return TestResult.TRUE
                else:
                    for runtime_slot in target.get_runtime_slots_gen(slot_types={self.child_slot}, bone_name_hash=None):
                        if runtime_slot.empty:
                            valid_count += 1
                            if valid_count >= self.slot_count_required:
                                return TestResult.TRUE
            elif self.slot_test_type.test_type == self.TEST_USED_SLOT:
                if isinstance(self.child_slot, str):
                    runtime_slot = RuntimeSlot(target, sims4.hash_util.hash32(self.child_slot), singletons.EMPTY_SET, False)
                    if runtime_slot is not None:
                        if not runtime_slot.empty:
                            if self.slot_test_type.object_type is not None:
                                for child in runtime_slot.children:
                                    if self.slot_test_type.object_type(child):
                                        break
                                else:
                                    return TestResult(False, 'None of the children objects were of the specified type. {} children={}', self.slot_test_type.object_type, runtime_slot.children)
                            return TestResult.TRUE
                elif self.slot_test_type.check_all_slots:
                    if all(not runtime_slot.empty for runtime_slot in target.get_runtime_slots_gen(slot_types={self.child_slot}, bone_name_hash=None)):
                        return TestResult.TRUE
                else:
                    for runtime_slot in target.get_runtime_slots_gen(slot_types={self.child_slot}, bone_name_hash=None):
                        if self.slot_test_type.object_type is not None:
                            for child in runtime_slot.children:
                                if self.slot_test_type.object_type(child):
                                    break
                            else:
                                return TestResult(False, 'None of the children objects were of the specified type. {} children={}', self.slot_test_type.object_type, runtime_slot.children)
                        valid_count += 1
                        if not runtime_slot.empty and valid_count >= self.slot_count_required:
                            return TestResult.TRUE
            elif self.slot_test_type.test_type == self.TEST_HAS_SLOT_TYPE:
                if isinstance(self.child_slot, str):
                    runtime_slot = RuntimeSlot(target, sims4.hash_util.hash32(self.child_slot), singletons.EMPTY_SET, False)
                    if runtime_slot is not None:
                        return TestResult.TRUE
                        if any(target.get_runtime_slots_gen(slot_types={self.child_slot}, bone_name_hash=None)):
                            return TestResult.TRUE
                elif any(target.get_runtime_slots_gen(slot_types={self.child_slot}, bone_name_hash=None)):
                    return TestResult.TRUE
        return TestResult(False, "SlotTest: participant doesn't meet slot availability requirements", tooltip=self.tooltip)

TunableSlotTest = TunableSingletonFactory.create_auto_factory(SlotTest)

class RelatedSlotsTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The subject of this slot test.""", tunable_type=ParticipantType, default=ParticipantType.Object), 'slot_tests': TunableList(description="""
            A list of slot tests that must all pass on a single part in order
            for that part to count.
            """, tunable=TunableTuple(description="""
                A tuple containing all the information for the slot tests.
                """, slot=TunableReference(description=""" 
                    A particular slot type to be tested.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE), class_restrictions=('SlotType',)), requires_child=OptionalTunable(description="""
                    If set to has children then there must be a child in the 
                    slot to pass the test.
                    
                    If not checked then the slot must be a empty in order to
                    pass the test.
                    """, disabled_name='No_Children', enabled_name='Has_Children', tunable=TunableTuple(description="""
                        A tuple holding all of the different tuning for what
                        matters about the child of a specified slot. For
                        instance the test for what kind of object you are 
                        looking for in this specific slot type.
                        """, object_type=OptionalTunable(description="""
                            A test for what type of object at least one of the
                            children of this slot must be.
                            """, tunable=TunableVariant(description="""
                                If set to definition id then at least one of the child
                                objects must pass the definition test specified.
                                
                                If set to object tags then at least one of the child
                                objects must pass the object tag test specified. 
                                """, definition_id=ObjectTypeFactory.TunableFactory(), object_tags=ObjectTagFactory.TunableFactory())))), count_required=Tunable(description="""
                    Minimum number of slots that must pass the test (to either be
                    empty or have children) before the requirement is met.
                    """, tunable_type=int, default=1))), 'parts_required': Tunable(description="""
            The number of parts that must pass all of the slot tests in order
            for this test to return True.
            """, tunable_type=int, default=1)}

    def get_expected_args(self):
        return {'test_targets': self.participant}

    def test_part(self, part):
        for entry in self.slot_tests:
            valid_count = 0
            for runtime_slot in part.get_runtime_slots_gen(slot_types={entry.slot}, bone_name_hash=None):
                if (entry.requires_child is None) == runtime_slot.empty:
                    if entry.requires_child is not None and entry.requires_child.object_type is not None:
                        for obj in runtime_slot.children:
                            if entry.requires_child.object_type(obj):
                                valid_count += 1
                    else:
                        valid_count += 1
                    if valid_count >= entry.count_required:
                        break
            else:
                return False
        return True

    @cached_test
    def __call__(self, test_targets=None):
        if test_targets is None:
            return TestResult(False, 'RelatedSlotsTest: There are no test targets', tooltip=self.tooltip)
        for target in test_targets:
            if target.is_part:
                if self.test_part(target):
                    if self.parts_required == 1:
                        return TestResult.TRUE
                    return TestResult(False, 'Running a related slot test against an object part {} with a required parts count > 1 ({}). This will always fail.', target, self.parts_required, tooltip=self.tooltip)
                    if target.parts:
                        valid_parts = 0
                        for part in target.parts:
                            if self.test_part(part):
                                valid_parts += 1
                                if valid_parts >= self.parts_required:
                                    return TestResult.TRUE
            elif target.parts:
                valid_parts = 0
                for part in target.parts:
                    if self.test_part(part):
                        valid_parts += 1
                        if valid_parts >= self.parts_required:
                            return TestResult.TRUE
        return TestResult(False, '{} Failed RelatedSlotTest. Not enough parts passed all of the slot tests.', test_targets, tooltip=self.tooltip)

