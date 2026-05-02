# Decompiled with unpyc3
from relationships.relationship_enums import RelationshipType
from sims4.tuning.tunable import TunableReference, TunablePackSafeReference, Tunable, TunableEnumEntry, TunableList, TunableMapping, TunableSet, TunableTuple, TunableResourceKey
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType
import services
import sims4.resources

class RelationshipGlobalTuning:
    REL_INSPECTOR_TRACK = TunableReference(description="""
        This is the track that the rel inspector follows.  Any bits that are
        apart of this track should NOT be marked visible unless you want them
        showing up in both places.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack')
    DEFAULT_PET_TO_SIM_TRACK = TunablePackSafeReference(description="""
        This is the default relationship track for pet to sim relationships
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack')
    DEFAULT_PET_TO_PET_TRACK = TunablePackSafeReference(description="""
        This is the default relationship track for pet to pet relationships
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack')
    CAREGIVER_RELATIONSHIP_BIT = TunableReference(description="""
        The relationship bit between a Sim and their caregiver, e.g. between a
        parent and a toddler.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    HAS_MET_RELATIONSHIP_BIT = TunableReference(description="""
        The relationship bit between two Sims that have met each other.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    MATCHMAKING_RELATIONSHIP_BIT = TunableReference(description="""
        The relationship bit automatically applied to sims who have met through the matchmaking
        app.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    NEIGHBOR_RELATIONSHIP_BIT = TunableReference(description="""
        The relationship bit automatically applied to sims who live on the same
        street but in difference households.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    MULTI_UNIT_NEIGHBOR_RELATIONSHIP_BIT = TunableReference(description="""
        The relationship bit automatically applied to sims who live in the same multi unit lot, but in 
        different households.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    NEIGHBOR_GIVEN_KEY_RELATIONSHIP_BIT = TunablePackSafeReference(description="""
        The relationship bit that signifies if you've given a key to someone.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    MIN_RELATIONSHIP_VALUE = Tunable(description="""
        The minimum value any relationship can be.
        """, tunable_type=float, default=100)
    MAX_RELATIONSHIP_VALUE = Tunable(description="""
        The maximum value any relationship can be.
        """, tunable_type=float, default=100)
    DEFAULT_RELATIONSHIP_VALUE = Tunable(description="""
        The default value for relationship track scores.
        """, tunable_type=float, default=0)
    DEFAULT_SHORT_TERM_CONTEXT_TRACK = TunableReference(description="""
        If no short-term context tracks exist for a relationship, use this
        default as the prevailing track.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('ShortTermContextRelationshipTrack',))
    DELAY_UNTIL_RELATIONSHIP_IS_CULLED = Tunable(description="""
        The amount of time, in sim minutes, that it takes before 
        a relationship is culled once all of the tracks have reached
        convergence.
        """, tunable_type=int, default=10)
    ENGAGEMENT_RELATIONSHIP_BIT = TunableReference(description="""
        The relationship bit between two Sims who have been engaged.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    MARRIAGE_RELATIONSHIP_BIT = TunableReference(description="""
        The marriage relationship bit. This tuning references the relationship bit signifying that 
        the sim is a spouse to someone. Whenever this bit is added to a sim's relationship, it has 
        the side effect of updating the spouse_sim_id on a sim's relationship tracker. If the bit 
        goes away, the field is cleared. 
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    STEADY_RELATIONSHIP_BIT = TunableReference(description="""
        The relationship bit between two Sims who are dating.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    SIGNIFICANT_OTHER_RELATIONSHIP_BITS = TunableList(description="""
        A list of relationship bits that mark the relationship as being between
        significant others.  Only one of these bits is required for the sims to
        be considered significant others.
        """, tunable=TunableReference(description="""
            A relationship bit that signifies that a sim is a significant other
            to someone else.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)))
    FEUD_TARGET = TunablePackSafeReference(description="""
        A reference to the bit a Sim has with a Sim they are Feuding with.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    TRAITS_OF_INTEREST = TunableList(description="""
        Traits that telemetry is interested in upon relationship changes or
        certain interactions, e.g. the Grim Reaper trait.
        These traits should ideally be mutually exclusive.
        """, tunable=TunableReference(description="""
            A significant trait.
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True))
    MEANINGFUL_RELATIONSHIP_BITS = TunableSet(description="""
        A set of relationship bits that represent a meaningful relationship.
        """, tunable=TunableReference(description="""
            A relationship bit that signifies that this is a meaningful relationship.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)))
    WORKPLACE_RIVAL_RELATIONSHIP_BITS = TunableList(description="""
        A list of references to the bit a Sim has with another Sim who is in the same career to make them rivals.
        """, tunable=TunableReference(description="""
            A relationship bit that signifies that this is a workplace rivalry.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True))
    ROMANCE_BIT_NOT_FOR_FAMILY = TunablePackSafeReference(description="""
        A reference to the romance bit that direct family members should avoid .
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT))
    DEFAULT_CUSTOM_RELATIONSHIP_LABEL_ICON = TunableResourceKey(description="""
            The icon to fallback to when the Custom Relationship Label Icon's
            save data is garbage data.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None)

@staticmethod
def mark_trope_bits(_instance_class, _tunable_name, _source, value):
    for trope_bit in value:
        trope_bit.is_trope_bit = True

class TropeGlobalTuning:
    TROPES = TunableSet(description="""
        A set of relationship bits that represent family dynamics tropes.
        """, tunable=TunableReference(description="""
            A relationship bit that represents a family dynamics trope.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.All, callback=mark_trope_bits)
    ROMANCE_TROPES = TunableSet(description="""
        A set of relationship bits that represent romance dynamics tropes.
        """, tunable=TunableReference(description="""
            A relationship bit that represents a romance dynamics trope.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.All, callback=mark_trope_bits)
    RELATIONSHIP_TYPE_TO_BIT = TunableMapping(description="""
        A mapping of relationship type to relationship bit.
        """, key_name='RelationshipType', key_type=TunableEnumEntry(tunable_type=RelationshipType, default=RelationshipType.NONE, binary_type=EnumBinaryExportType.EnumUint32), value_name='RelationshipBit', value_type=TunablePackSafeReference(description="""
            A relationship bit that maps to the specified relationship type.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)), tuple_name='RelationshipTypeToBit', export_modes=ExportModes.ClientBinary)
    RELATIONSHIP_TYPE_TO_AVAILABLE_TROPES = TunableMapping(description="""
        A mapping of relationship type to all tropes available for that relationship type.
        """, key_name='RelationshipType', key_type=TunableEnumEntry(tunable_type=RelationshipType, default=RelationshipType.NONE, binary_type=EnumBinaryExportType.EnumUint32), value_name='AvailableTropes', value_type=TunableList(description="""
            A list of Tropes that are available to a Sim with this Relationship Type.
            """, tunable=TunableReference(description="""
                The Trope that is available to a Sim with this Relationship Type.
                """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True)), tuple_name='RelationshipTypeToAvailableTropes', export_modes=ExportModes.ClientBinary)
    RELATIONSHIP_TYPE_TO_AVAILABLE_ROMANCE_TROPES = TunableMapping(description="""
        A mapping of relationship type to all romance tropes available for that relationship type.
        """, key_name='RelationshipType', key_type=TunableEnumEntry(tunable_type=RelationshipType, default=RelationshipType.NONE, binary_type=EnumBinaryExportType.EnumUint32), value_name='AvailableTropes', value_type=TunableList(description="""
            A list of Tropes that are available to a Sim with this Relationship Type.
            """, tunable=TunableReference(description="""
                The Trope that is available to a Sim with this Relationship Type.
                """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True)), tuple_name='RelationshipTypeToAvailableTropes', export_modes=ExportModes.ClientBinary)
    RECIPROCAL_TROPES = TunableList(description="""
        A list of tuples that contain reciprocal unidirectional tropes, used by Client to correctly assign tropes to
        Sims in CAS.
        """, tunable=TunableTuple(description="""
            A tuple of reciprocal tropes.
            """, authority_trope=TunableReference(description="""
                The authority trope that should be reciprocated.
                """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), subordinate_trope=TunableReference(description="""
                The subordinate trope that should be reciprocated.
                """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_class_name='ReciprocalTropes'), export_modes=ExportModes.ClientBinary)

