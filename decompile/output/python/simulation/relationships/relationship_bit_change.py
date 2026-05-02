# Decompiled with unpyc3
from element_utils import build_critical_section_with_finally
from sims.genealogy_tracker import FamilyRelationshipIndex
from interactions import ParticipantType
from interactions.utils.loot_basic_op import BaseLootOperation
from relationships.relationship_enums import RelationshipDirection
from sims4.tuning.tunable import TunableList, TunableTuple, TunableReference, TunableEnumEntry, TunableFactory, Tunable, TunablePackSafeReference, TunableEnumSet
import enum
import interactions.utils
import services
import sims4.log
from singletons import DEFAULT
from statistics.statistic_ops import HideRelationshipMixin
logger = sims4.log.Logger('Relationship')

class RelationshipBitOperationType(enum.Int):
    INVALID = 0
    ADD = 1
    REMOVE = 2

class RelationshipBitProperty(enum.Int):
    ADOPTED = 0

class RelationshipBitChange(HideRelationshipMixin, BaseLootOperation):
    FACTORY_TUNABLES = {'bit_operations': TunableList(description="""
            List of operations to perform.
            """, tunable=TunableTuple(description="""
                Tuple describing the operation to perform.
                """, bit=TunableReference(description="""
                    The bit to be manipulated.
                    """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)), operation=TunableEnumEntry(description="""
                    The operation to perform.
                    """, tunable_type=RelationshipBitOperationType, default=RelationshipBitOperationType.INVALID, invalid_enums=(RelationshipBitOperationType.INVALID,)), recipients=TunableEnumEntry(description="""
                    The Sim(s) to apply the bit operation to.
                    """, tunable_type=ParticipantType, default=ParticipantType.Invalid, invalid_enums=(ParticipantType.Invalid,)), targets=TunableEnumEntry(description="""
                    The target Sim(s) for each bit interaction.
                    """, tunable_type=ParticipantType, default=ParticipantType.Invalid, invalid_enums=(ParticipantType.Invalid,)), allow_readdition=Tunable(description="""
                    If checked, will re-add a relbit to a relationship even if
                    that relbit already exists in that relationship. If False,
                    won't. This can affect applied loots, telemetry events, 
                    or other gameplay systems.
                    """, tunable_type=bool, default=True), is_parent_relationship=Tunable(description="""
                    Check this if the specified operation is adding a parent relationship 
                    (Sim A is parent of Sim B)
                    We will then update the genealogy tracker so that we can correctly
                    identify incestuous relationships. 
                    Use this when setting parent relationships for premades not 
                    in this same household, for example.
                    """, tunable_type=bool, default=False), sync_with_family_tree=Tunable(description="""
                    If this relbit type is under Family Tree Service management (please check module tuning for the 
                    Family Tree Service), then keeping it in sync with Family Tree allows the Family Tree Service to
                    archive (remove) it on loading if no actual valid chain of parental connections representing this 
                    relbit is found between nodes of the Family Tree.
            
                    Disabling this checkbox allows to set family relbits like Cousins or Uncle/Aunt without having 
                    them automatically removed on the next loading if no full path is available in the family tree. 
                    This is to support the legacy setups of the family relbits for Scenario and Drama Node relationship
                    loots.
                    """, tunable_type=bool, default=True), properties=TunableEnumSet(description="""
                    Options for this bit.
                    """, enum_type=RelationshipBitProperty, allow_empty_set=True), relationship_score=Tunable(description="""
                    The relationship score to add to the sims.
                    """, default=0, tunable_type=int), relationship_track=TunablePackSafeReference(description="""
                    The relationship track to which the score is applied
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', allow_none=True))), 'locked_args': {'subject': ParticipantType.Invalid, 'subject_filter_tests': None, 'target_filter_tests': None}}

    def __init__(self, bit_operations, **kwargs):
        super().__init__(**kwargs)
        self._bit_operations = bit_operations

    @property
    def subject(self):
        for bit_op in self._bit_operations:
            return bit_op.recipients

    @property
    def loot_type(self):
        return interactions.utils.LootType.RELATIONSHIP_BIT

    def apply_to_resolver(self, resolver, skip_test=False):
        if not skip_test and not self.test_resolver(resolver):
            return (False, None)
        participant_cache = dict()
        for bit_operation in self._bit_operations:
            if bit_operation.recipients not in participant_cache:
                participant_cache[bit_operation.recipients] = resolver.get_participants(bit_operation.recipients)
            if bit_operation.targets not in participant_cache:
                participant_cache[bit_operation.targets] = resolver.get_participants(bit_operation.targets)
        for bit_operation in self._bit_operations:
            for recipient in participant_cache[bit_operation.recipients]:
                for target in participant_cache[bit_operation.targets]:
                    if recipient == target:
                        continue
                    if recipient == ParticipantType.AllRelationships:
                        for recipient_sim_info in target.relationship_tracker.get_target_sim_infos():
                            if recipient_sim_info is not None:
                                self._perform_bit_operation(recipient_sim_info, target, bit_operation, allow_readdition=bit_operation.allow_readdition)
                                target.relationship_tracker.add_relationship_score(target_sim_id=recipient_sim_info.sim_id, increment=bit_operation.relationship_score, track=bit_operation.relationship_track if bit_operation.relationship_track else DEFAULT)
                    elif target == ParticipantType.AllRelationships:
                        for target_sim_info in recipient.relationship_tracker.get_target_sim_infos():
                            self._perform_bit_operation(recipient, target_sim_info, bit_operation, allow_readdition=bit_operation.allow_readdition)
                            recipient.relationship_tracker.add_relationship_score(target_sim_id=target_sim_info.sim_id, increment=bit_operation.relationship_score, track=bit_operation.relationship_track if bit_operation.relationship_track else DEFAULT)
                    else:
                        self._perform_bit_operation(recipient, target, bit_operation, allow_readdition=bit_operation.allow_readdition)
                        recipient.relationship_tracker.add_relationship_score(target_sim_id=target.sim_id, increment=bit_operation.relationship_score, track=bit_operation.relationship_track if bit_operation.relationship_track else DEFAULT)
        return (True, None)

    def _perform_bit_operation(self, recipient, target, bit_operation, allow_readdition=True):
        if bit_operation.operation == RelationshipBitOperationType.ADD:
            recipient.relationship_tracker.add_relationship_bit(target.sim_id, bit_operation.bit, allow_readdition=allow_readdition)
            if bit_operation.is_parent_relationship:
                recipient.add_parent_relations(target, None, is_adopted=RelationshipBitProperty.ADOPTED in bit_operation.properties)
            elif bit_operation.bit is not None and services.family_tree_service().is_genealogy_bit(bit_operation.bit) and not bit_operation.sync_with_family_tree:
                recipient.genealogy.pin_family_relbit(target.sim_id, bit_operation.bit)
                if bit_operation.bit.directionality == RelationshipDirection.BIDIRECTIONAL:
                    target.genealogy.pin_family_relbit(recipient.sim_id, bit_operation.bit)
        elif bit_operation.operation == RelationshipBitOperationType.REMOVE:
            if recipient.relationship_tracker.has_bit(target.sim_id, bit_operation.bit):
                recipient.relationship_tracker.remove_relationship_bit(target.sim_id, bit_operation.bit)
        else:
            raise NotImplementedError
        self.apply_hide_relationship(recipient.sim_id, target.sim_id)

class TunableRelationshipBitElement(TunableFactory):

    @staticmethod
    def _factory(interaction, relationship_bits_begin, relationship_bits_end, sequence=()):

        def begin(_):
            relationship_bits_begin.apply_to_resolver(interaction.get_resolver())

        def end(_):
            relationship_bits_end.apply_to_resolver(interaction.get_resolver())

        return build_critical_section_with_finally(begin, sequence, end)

    def __init__(self, description='A book-ended set of relationship bit operations.', **kwargs):
        super().__init__(relationship_bits_begin=RelationshipBitChange.TunableFactory(description='A list of relationship bit operations to perform at the beginning of the interaction.'), relationship_bits_end=RelationshipBitChange.TunableFactory(description='A list of relationship bit operations to performn at the end of the interaction'), description=description)

    FACTORY_TYPE = _factory

