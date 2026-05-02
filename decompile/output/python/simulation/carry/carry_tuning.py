# Decompiled with unpyc3
import enum
from event_testing.tests import TunableTestSet
from postures import PostureTrack
from routing.portals.portal_tuning import PortalFlags
from sims.sim_info_types import SpeciesExtended
from sims4.tuning.tunable import TunableReference, TunableTuple, TunableMapping, TunableEnumEntry, TunableList, TunablePackSafeReference, Tunable, TunableRange, OptionalTunable, TunableEnumFlags
import services
import sims4.resources
from sims4.tuning.tunable_hash import TunableStringHash32
from tunable_multiplier import TestedSum

class CarryPostureStaticTuning:
    POSTURE_CARRY_NOTHING = TunableReference(description="""
            Reference to the posture that represents carrying nothing
            """, manager=services.get_instance_manager(sims4.resources.Types.POSTURE), class_restrictions='CarryingNothing')
    POSTURE_CARRY_OBJECT = TunableReference(description="""
        Reference to the posture that represents carrying an Object
        """, manager=services.get_instance_manager(sims4.resources.Types.POSTURE), class_restrictions='CarryingObject')

class CarryTuning:
    RALLY_INTERACTION_CARRY_RULES = TunableTuple(description="""
        Global rules related to carry while running rally interactions.
        """, min_carry_distance=Tunable(description="""
            Only initiate carry if the carryable sim's route distance is larger than this min distance. 
            """, tunable_type=float, default=1), wait_to_carry_affordance=TunableReference(description="""
            The affordance to push to a carrying sim while they are waiting the carryable sim to drag them into carry.
            This affordance is just for the player UI feedback purpose, should do nothing but show an icon in the
            interaction queue indicating the sim is doing something.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)))
    CARRY_PATH_CONSTRAINT_RULES = TunableTuple(description="""
        Global rules related to Carry Path Constraint.
        """, min_carry_distance=Tunable(description="""
            Only initiate carry if the carryable sim's route distance is larger than this min distance. 
            """, tunable_type=float, default=1))
    CARRYABLE_SIMS_FIXUP_RULES = TunableTuple(description="""
        Fixup rules for carryable sims in different scenarios (such as after travel, moving into a lot, being adopted)
        We use these rules to carry sims (especially infants) immediately in those scenarios so they won't look bad
        laying on the ground. Note that this takes higher precedence than PERSIST_CARRIED_SIMS_FIXUP_RULES, which is 
        only used so that sims that were already being carried look like they're being carried by the same carriers 
        after travel.
        """, carry_hand_affordance_mappings=TunableMapping(description="""
            A mapping of carry hand to carry rules. Usually each hand can carry one carryable sim.
            """, key_type=TunableEnumEntry(description="""
                The carrying sim's carry hand.
                """, tunable_type=PostureTrack, default=PostureTrack.RIGHT), value_type=TunableList(description="""
                Carry owning affordances and corresponding joint for the carry hand.
                """, tunable=TunableTuple(owning_affordance=TunablePackSafeReference(description="""
                        The affordance to push a Sim to carry the carryable sim. We run 
                        affordance tests against the carryable sim, if all affordances 
                        in the list fails we will skip that sim and try the next carryable sim.
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), parenting_joint=TunableStringHash32(description="""
                        The joint of the carrier sim to parent the carryable sim to.
                        """), parenting_joint_pet=TunableStringHash32(description="""
                        The joint of the carrier sim to parent the carryable pet to.
                        """)))), priority_test_sums=TestedSum.TunableFactory(description="""
            Tested sums to create a priority list for carryable sims. We will try to carry sims
            who has highest scores first.
            """), carryable_sim_eligibility_tests=TunableTestSet(description="""
            Tunable tests that run on carryable sims to check if we should carry 
            them at all.
            """), carrying_sim_eligibility_tests=TunableTestSet(description="""
            Tunable tests that run on carrying sims to check eligibility for
            carrying any sim.
            """))
    MAXIMUM_PUTDOWN_DERAILMENT = TunableRange(description="""
        The maximum putdown derailment request for each interaction.
        An interaction will request putdown derailment to wait for the carried sim to be putdown somewwhere.
        After the initial putdown, the interaction may keep requesting putdown derailment if the new location
        still doesn't satisfy the constraint (either due to bugs or as designed). To prevent them from getting
        into this pickup-putdown loop, we added this constant to restrict the maximum derailment request.
        """, tunable_type=int, default=1, minimum=1)
    PUTDOWN_DERAILMENT_INTERACTION_MAP = TunableMapping(description="""
        Mapping of specific interactions to a maximum putdown derailment request count.
        The values tuned here will override the MAXIMUM_PUTDOWN_DERAILMENT tuned value 
        ONLY for the interactions tuned here.
        """, key_type=TunablePackSafeReference(description="""
            The interaction requesting putdown derailments.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), value_type=TunableRange(description="""
            The maximum putdown derailment request count for this interaction.
            """, tunable_type=int, default=1, minimum=1))
    CARRIED_SIM_PROXY_AFFORDANCE = TunableReference(description="""
        The CarriedSimProxyInteraction a carried sim plays when a carrier
        requests them via link_carried_sims in a paired interaction. Used
        to link the carrier and carried sim so that cancelling either the
        original interaction or the proxy will cancel the other, and
        otherwise last for an equivalent lifetime.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    HORSE_SATISFY_CONSTRAINTS_INTERACTION = TunablePackSafeReference(description="""
        The HorseSatisfyConstraintSuperInteraction is used by the transition
        sequence to route a horse closer before attempting to dismount in the 
        event that dismount is no longer required after routing.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    PERSIST_CARRIED_SIMS_FIXUP_RULES = TunableMapping(description="""
        Mapping of species to fixup rules for persisting certain carried sims 
        after travel. Used to match carried sims to their carriers so that 
        they look like they've been carried through travel. Note that this
        takes lower precedence than CARRYABLE_SIMS_FIXUP_RULES, which attaches
        carryable sims to carriers regardless of whether they were being carried
        before travel.
        """, key_name='species', key_type=TunableEnumEntry(description="""
            The extended species that these rules run for.
            """, tunable_type=SpeciesExtended, default=SpeciesExtended.HUMAN), value_name='carry_rules', value_type=TunableTuple(eligibility_tests=TunableTestSet(description="""
                Tunable tests that run on carrying sims to check eligibility for
                persisting carry after travel. If passed, will try to restore their
                current carrying state after travel.
                """), owning_affordance=TunablePackSafeReference(description="""
                The affordance to push a Sim to carry the carryable sim. This is a
                direct species mapping for now, and is limited to carrying one sim
                on the specified carry track hand.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), carry_track_hand=TunableEnumEntry(description="""
                The carrying sim's carry hand.
                """, tunable_type=PostureTrack, default=PostureTrack.RIGHT), parenting_joint=TunableStringHash32(description="""
                The joint of the carrier sim to parent the carryable sim to.
                """)))
    FAIRY_SIM_CARRYING_PORTAL_FLAGS = TunableTuple(description="""
        Override PortalFlags bits on a fairy Sim's routing context
        when the fairy Sim is carrying another Sim.
        """, apply_to_back_carries=Tunable(description="""
            If true, the Fairy Sim Carrying Portal Flags tuning
            will apply to fairies performing back carries with
            another Sim. Not affected by object carries.
            """, tunable_type=bool, default=False), apply_to_front_carries=Tunable(description="""
            If true, the Fairy Sim Carrying Portal Flags tuning
            will apply to fairies performing front carries with
            another Sim. Not affected by object carries.
            """, tunable_type=bool, default=False), flying_walkstyle_trait=TunablePackSafeReference(description="""
            Only fairy Sims with this walkstyle trait will
            have their portal flags changed by this tuning.
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',)), set_flags=OptionalTunable(TunableTuple(description="""
                Tuple of allowance, discouragement, and exclusion flags that will be set
                on the fairy Sim's routing context for the duration of the carry posture.
                """, portal_allowance_flags=TunableEnumFlags(description="""
                    Bits tuned here will be set on the fairy Sim's
                    allowed portal flags. When the fairy Sim is no longer
                    carrying another Sim, the tuned bits will be unset.
                    
                    NOTE: This functionality does not care what the existing 
                    value of the bits are, and this will do exactly what it 
                    says, overwriting any previous value.
                    """, enum_type=PortalFlags, allow_no_flags=True), portal_discouragement_flags=TunableEnumFlags(description="""
                    Bits tuned here will be set on the fairy Sim's
                    discouragement portal flags. When the fairy Sim is no longer
                    carrying another Sim, the tuned bits will be unset.
                    
                    NOTE: This functionality does not care what the existing 
                    value of the bits are, and this will do exactly what it 
                    says, overwriting any previous value.
                    """, enum_type=PortalFlags, allow_no_flags=True), portal_exclusion_flags=TunableEnumFlags(description="""
                    Bits tuned here will be set on the fairy Sim's
                    exclusion portal flags. When the fairy Sim is no longer
                    carrying another Sim, the tuned bits will be unset.

                    NOTE: This functionality does not care what the existing 
                    value of the bits are, and this will do exactly what it 
                    says, overwriting any previous value.
                    """, enum_type=PortalFlags, allow_no_flags=True))), unset_flags=OptionalTunable(TunableTuple(description="""
                Tuple of allowance, discouragement, and exclusion flags to be removed 
                from the fairy Sim's routing context for the duration of the carry posture.
                """, portal_allowance_flags=TunableEnumFlags(description="""
                    Bits tuned here will be unset on the fairy Sim's
                    allowed portal flags. When the fairy Sim is no longer
                    carrying another Sim, the tuned bits will be set.
                    
                    NOTE: This functionality does not care what the existing 
                    value of the bits are, and this will do exactly what it 
                    says, overwriting any previous value.
                    """, enum_type=PortalFlags, allow_no_flags=True), portal_discouragement_flags=TunableEnumFlags(description="""
                    Bits tuned here will be unset on the fairy Sim's
                    discouragement portal flags. When the fairy Sim is no longer
                    carrying another Sim, the tuned bits will be set.
                    
                    NOTE: This functionality does not care what the existing 
                    value of the bits are, and this will do exactly what it 
                    says, overwriting any previous value.
                    """, enum_type=PortalFlags, allow_no_flags=True), portal_exclusion_flags=TunableEnumFlags(description="""
                    Bits tuned here will be unset on the fairy Sim's
                    exclusion portal flags. When the fairy Sim is no longer
                    carrying another Sim, the tuned bits will be set.

                    NOTE: This functionality does not care what the existing 
                    value of the bits are, and this will do exactly what it 
                    says, overwriting any previous value.
                    """, enum_type=PortalFlags, allow_no_flags=True))))

class CarryTransitionState(enum.Int):
    NOT_STARTED = 0
    WAITING = 1
    FINISHED = 2
    LOCKED = 3

