# Decompiled with unpyc3
import collections
from autonomy.autonomy_modifier_enums import SuperAffordanceSuppression, SuppressionCheckOption
from buffs.tunable import TunableBuffReference
from event_testing.tests import TunableTestSet
from game_effect_modifier.base_game_effect_modifier import BaseGameEffectModifier
from game_effect_modifier.game_effect_type import GameEffectType
from interactions import ParticipantType
from interactions.constraint_variants import TunableConstraintVariant
from objects.components.statistic_types import StatisticComponentGlobalTuning
from sims4.collections import FrozenAttributeDict, RestrictedFrozenAttributeDict
from sims4.repr_utils import standard_auto_repr
from sims4.tuning.geometric import TunableDistanceSquared
from sims4.tuning.tunable import TunableMapping, Tunable, TunableList, TunableSingletonFactory, TunableEnumEntry, TunableReference, OptionalTunable, TunableTuple, TunableEnumFlags, TunableVariant, TunableRange, TunableSet
from sims4.tuning.tunable_base import FilterTag
from singletons import DEFAULT
from snippets import TunableAffordanceFilterSnippet
from statistics.base_statistic import StatisticChangeDirection
from statistics.commodity import Commodity
from statistics.life_skill_statistic import LifeSkillStatistic
from statistics.tunable import CommodityDecayModifierMapping, StatisticCategoryModifierMapping
import enum
import services
import sims4.log
import sims4.resources
import snippets
import statistics.skill
import statistics.statistic
import tag
logger = sims4.log.Logger('AutonomyModifiers', default_owner='rfleig')

class OffLotAutonomyRules(enum.Int):
    DEFAULT = 0
    ON_LOT_ONLY = 1
    SHARED_SPACE_ONLY = 2
    OFF_LOT_ONLY = 3
    UNLIMITED = 4
    RESTRICTED = 5
    ANCHORED = 6
    BUSINESS_EMPLOYEE = 7
    BUSINESS_CUSTOMER = 8

SkillTagMultiplier = collections.namedtuple('SkillTagMultiplier', ['multiplier', 'apply_direction'])

class TunableOffLotAutonomy(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(description="""
                The rules to apply for how autonomy handle on-lot and off-lot
                targets.
                
                DEFAULT:
                    Off-lot sims who are outside the lot's tolerance will not autonomously perform
                    interactions on the lot. Sims will only autonomously perform off-lot
                    interactions within their off-lot radius.
                ON_LOT_ONLY:
                    Sims will only consider targets on the active lot.
                SHARED_SPACE_ONLY:
                    Sims will only consider targets on the shared space of active lot.
                OFF_LOT_ONLY:
                    Sims will only consider targets that are off the active lot.
                UNLIMITED:
                    Sims will consider all objects regardless of on/off lot status.
                FESTIVAL:
                    Sims will consider all objects within the festival area.
                ANCHORED:
                    Sims will only consider objects within a tuned radius of
                    autonomy anchor objects. Anchor objects can be objects that
                    match a tag, sims that match a buff, or set by external
                    systems.
                BUSINESS_EMPLOYEE:
                    Sims will not use objects that are in a Private Dynamic Area
                BUSINESS_CUSTOMER:
                    Sims will not use objects that are in a Private Dynamic Area or Employee only Dynamic Area
                """, default_behavior=TunableTuple(description="""
                    Off-lot sims who are outside the lot's tolerance will not autonomously perform
                    interactions on the lot. Sims will only autonomously perform off-lot
                    interactions within their off-lot radius.
                    """, locked_args={'rule': OffLotAutonomyRules.DEFAULT, 'anchor_tag': None, 'anchor_buff': None}, tolerance=Tunable(description="""
                        This is how many meters the Sim can be off of the lot while still being 
                        considered on the lot for the purposes of autonomy.  For example, if 
                        this is set to 5, the sim can be 5 meters from the edge of the lot and 
                        still consider all the objects on the lot for autonomy.  If the sim were 
                        to step 6 meters from the lot, the sim would be considered off the lot 
                        and would only score off-lot objects that are within the off lot radius.
                        """, tunable_type=float, default=7.5), radius=TunableRange(description="""
                        The radius around the sim in which he will consider off-lot objects.  If it is 
                        0, the Sim will not consider off-lot objects at all.  This is not recommended 
                        since it will keep them from running any interactions unless they are already 
                        within the tolerance for that lot (set with Off Lot Tolerance).
                        """, tunable_type=float, default=25, minimum=0)), on_lot_only=TunableTuple(description="""
                    Sims will only consider targets on the active lot.
                    """, locked_args={'rule': OffLotAutonomyRules.ON_LOT_ONLY, 'tolerance': 0, 'radius': 0, 'anchor_tag': None, 'anchor_buff': None}), shared_space_only=TunableTuple(description="""
                    Sims will only consider targets on the shared space/common space of active lot. 
                    """, locked_args={'rule': OffLotAutonomyRules.SHARED_SPACE_ONLY, 'tolerance': 0, 'radius': 0, 'anchor_tag': None, 'anchor_buff': None}), off_lot_only=TunableTuple(description="""
                    Sims will only consider targets that are off the active lot. 
                    """, locked_args={'rule': OffLotAutonomyRules.OFF_LOT_ONLY, 'tolerance': 0, 'anchor_tag': None, 'anchor_buff': None}, radius=TunableRange(description="""
                        The radius around the sim in which he will consider off-lot objects.  If it is 
                        0, the Sim will not consider off-lot objects at all.  This is not recommended 
                        since it will keep them from running any interactions unless they are already 
                        within the tolerance for that lot (set with Off Lot Tolerance).
                        """, tunable_type=float, default=1000, minimum=0)), unlimited=TunableTuple(description="""
                    Sims will consider all objects regardless of on/off lot
                    status.
                    """, locked_args={'rule': OffLotAutonomyRules.UNLIMITED, 'tolerance': 0, 'radius': 1000, 'anchor_tag': None, 'anchor_buff': None}), restricted=TunableTuple(description="""
                    Sims will consider all objects in the restricted open
                    street autonomy area.  This is defined by points in world
                    builder so please make sure that world builder has setup
                    the objects before trying to use this option.
                    """, locked_args={'rule': OffLotAutonomyRules.RESTRICTED, 'tolerance': 0, 'radius': 0, 'anchor_tag': None, 'anchor_buff': None}), anchored=TunableTuple(description="""
                    Sims will only consider targets that are off the active lot. 
                    """, locked_args={'rule': OffLotAutonomyRules.ANCHORED, 'tolerance': 0}, radius=TunableRange(description="""
                        The radius around the anchoring point in which the sim will consider objects.
                        This point must be set on the autonomy component.
                        
                        Designers: Please make sure this autonomy modifier is attached to a role or 
                        other other gameplay system that will correctly set the anchoring point before
                        you set this. Or set the anchor tag on this tunable.
                        """, tunable_type=float, default=50, minimum=0), anchor_tag=OptionalTunable(description="""
                        If enabled, this will set the autonomy anchor to all
                        objects that match the tuned tag.
                        """, tunable=TunableEnumEntry(description="""
                            The tag used to find an object to be an anchor.
                            """, tunable_type=tag.Tag, default=tag.Tag.INVALID)), anchor_buff=OptionalTunable(description="""
                        If enabled, this will set the autonomy anchor to all
                        sims that match the tuned buff.
                        """, tunable=TunableBuffReference(description="""
                            The buff in question.
                            """))), business_employee=TunableTuple(description="""
                    Sims will only consider objects located in public and employee only areas defined by dynamic areas.
                    """, locked_args={'rule': OffLotAutonomyRules.BUSINESS_EMPLOYEE, 'tolerance': 0, 'radius': 0, 'anchor_tag': None, 'anchor_buff': None}), business_customer=TunableTuple(description="""
                    Sims will only consider objects located in public area defined by dynamic areas.
                    """, locked_args={'rule': OffLotAutonomyRules.BUSINESS_CUSTOMER, 'tolerance': 0, 'radius': 0, 'anchor_tag': None, 'anchor_buff': None}), default='default_behavior')

class AutonomyModifier(BaseGameEffectModifier):
    STATISTIC_RESTRICTIONS = (statistics.commodity.Commodity, statistics.statistic.Statistic, statistics.skill.Skill, LifeSkillStatistic, 'RankedStatistic')
    ALWAYS_WHITELISTED_AFFORDANCES = TunableAffordanceFilterSnippet(description="""
        Any affordances tuned to be compatible with this filter will always be
        allowed. This is useful for stuff like death and debug interactions,
        which should never be disallowed by an autonomy modifier.
        """)

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value):
        for (situation_type, multiplier) in value.situation_type_social_score_multiplier.items():
            if multiplier == 1:
                logger.error('A situation type social score multiplier currently has a tuned multiplier of 1. This is invalid, please change to a value other than 1 or delete the entry. Class: {} Situation Type: {}', instance_class, situation_type)

    FACTORY_TUNABLES = {'verify_tunable_callback': _verify_tunable_callback, 'description': """
            An encapsulation of a modification to Sim behavior.  These objects
            are passed to the autonomy system to affect things like scoring,
            which SI's are available, etc.
            """, 'provided_affordance_compatibility': TunableAffordanceFilterSnippet(description="""
            Tune this to provide suppression to certain affordances when an object has
            this autonomy modifier.
            EX: Tune this to exclude all on the buff for the maid to prevent
                other sims from trying to chat with the maid while the maid is
                doing her work.
            To tune if this restriction is for autonomy only, etc, see
            super_affordance_suppression_mode.
            Note: This suppression will also apply to the owning sim! So if you
                prevent people from autonomously interacting with the maid, you
                also prevent the maid from doing self interactions. To disable
                this, see suppress_self_affordances.
            """), 'affordance_compatibility': OptionalTunable(description="""
            Tune this to suppress certain autonomous affordances run by a sim when the sim has this modifier.
            """, tunable=TunableAffordanceFilterSnippet()), 'autonomy_constraints': TunableList(description="""
            A list of constraints the autonomy interaction must fulfill in order to
            be considered.
            """, tunable=TunableTuple(constraint=TunableConstraintVariant(description="""
                    A constraint the autonomy interaction must fulfill in order to
                    be considered.
                    """), target_to_self=Tunable(description="""
                    If enabled, the constraint will be targeting to the sim having this modifier.
                    If disabled, the constraint will be targeting to the target of the autonomy aop candidate. 
                    """, tunable_type=bool, default=False))), 'super_affordance_suppression_mode': TunableEnumEntry(description="""
            Setting this defines how to apply the settings tuned in Super Affordance Compatibility.""", tunable_type=SuperAffordanceSuppression, default=SuperAffordanceSuppression.AUTONOMOUS_ONLY), 'super_affordance_suppress_on_add': Tunable(description="""
            If checked, then the suppression rules will be applied when the
            modifier is added, potentially canceling interactions the owner is
            running.
            """, tunable_type=bool, default=False), 'suppress_self_affordances': Tunable(description="""
            If checked, the super affordance compatibility tuned for this 
            autonomy modifier will also apply to the sim performing self
            interactions.
            
            If not checked, we will not do provided_affordance_compatibility checks
            if the target of the interaction is the same as the actor.
            
            Ex: Tune the maid's provided_affordance_compatibility to exclude all
                so that other sims will not chat with the maid. But disable
                suppress_self_affordances so that the maid can still perform
                interactions on herself (such as her No More Work interaction
                that tells her she's finished cleaning).
            """, tunable_type=bool, default=True), 'score_multipliers': TunableMapping(description="""
                Mapping of statistics to multipliers values to the autonomy
                scores.  EX: giving motive_bladder a multiplier value of 2 will
                make it so that that motive_bladder is scored twice as high as
                it normally would be.
                """, key_type=TunableReference(services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=STATISTIC_RESTRICTIONS, description="""
                    The stat the multiplier will apply to.
                    """), value_type=Tunable(float, 1, description="""
                    The autonomy score multiplier for the stat.  Multiplies
                    autonomy scores by the tuned value.
                    """)), 'static_commodity_score_multipliers': TunableMapping(description="""
                Mapping of statistics to multipliers values to the autonomy
                scores.  EX: giving motive_bladder a multiplier value of 2 will
                make it so that that motive_bladder is scored twice as high as
                it normally would be.
                """, key_type=TunableReference(description="""
                    The static commodity the multiplier will apply to.
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATIC_COMMODITY), pack_safe=True), value_type=Tunable(float, 1, description="""
                    The autonomy score multiplier for the static commodity.  Multiplies
                    autonomy scores by the tuned value.
                    """)), 'relationship_score_multiplier_with_buff_on_target': TunableMapping(description="""
                Mapping of buffs to multipliers.  The buff must exist on the TARGET sim.
                If it does, this value will be multiplied into the relationship score.
                
                Example: The make children desire to socialize with children, you can add 
                this autonomy modifier to the child's age buff.  You can then map it with 
                a key to the child buff to apply a positive multiplier.  An alternative 
                would be to create a mapping to every other age and apply a multiplier that 
                is smaller than 1.
                """, key_type=TunableReference(services.get_instance_manager(sims4.resources.Types.BUFF), description="""
                    The buff that the target sim must have to apply this multiplier.
                    """), value_type=Tunable(float, 1, description="""
                    The multiplier to apply.
                    """)), 'tested_relationship_score_multipliers': TunableList(description="""
                List of TestSet and relationship multiplier tuples.  For each tuple,
                if the Sim passes the TestSet, the corresponding multiplier will
                be multiplied into the relationship score.
                """, tunable=TunableTuple(tests=TunableTestSet(description="""
                        A series of tests that must pass in order for multiplier to
                        be applied.
                        """), multiplier=Tunable(description="""
                        The relationship multiplier to apply.
                        """, tunable_type=float, default=1))), 'locked_stats': TunableList(TunableReference(services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=STATISTIC_RESTRICTIONS, pack_safe=True, description="""
                    The stat the modifier will apply to.
                    """), description="""
                List of the stats we locked from this modifier.  Locked stats
                are set to their maximum values and then no longer allowed to
                decay.
                """), 'locked_stats_autosatisfy_on_unlock': Tunable(description="""
            If true, locked stats will be set to the value on the auto
            satisfy curve when unlocked.  If false they will remain as-is.
            (i.e. maxed)
            """, tunable_type=bool, default=True), 'decay_modifiers': CommodityDecayModifierMapping(description="""
                Statistic to float mapping for decay modifiers for
                statistics.  All decay modifiers are multiplied together along
                with the decay rate.
                """), 'decay_modifier_by_category': StatisticCategoryModifierMapping(description="""
                Statistic Category to float mapping for decay modifiers for
                statistics. All decay modifiers are multiplied together along with
                decay rate.
                """), 'skill_tag_modifiers': TunableMapping(description="""
                The skill_tag to float mapping of skill modifiers.  Skills with
                these tags will have their amount gained multiplied by the
                sum of all the tuned values.
                """, key_type=TunableEnumEntry(tag.Tag, tag.Tag.INVALID, description="""
                    What skill tag to apply the modifier on.
                    """), value_type=Tunable(float, 0)), 'commodities_to_add': TunableList(TunableReference(services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=statistics.commodity.Commodity, pack_safe=True), description="""
                Commodites that are added while this autonomy modifier is
                active.  These commodities are removed when the autonomy
                modifier is removed.
                """), 'commodities_value_persist_for_travel': Tunable(description="""
            If checked, value of commodities added from this modifier will persist
            through travel. This only works for commodities those have \"Persisted Tuning\"
            checked. Also please note commodities themselves won't persist, we record
            their value before travel and set the value back once arrived the destination.
            
            If not checked, value of commodities added from this modifier will not persist
            through travel. Commodities will be re-added and start from their initial value.
            
            Ex: Check this for Buff_Trait_Loner's autonomy modifier will make its attached
            Commodity_Trait_Loner_Solitude's value persist through travel. So when the sim
            arrives another lot, the commodity's value will be set back to that just before
            the travel, so its \"Happy Loner\" buff can persist as a consequence.
            """, tunable_type=bool, default=False), 'only_scored_stats': OptionalTunable(TunableList(TunableReference(services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=STATISTIC_RESTRICTIONS), description="""
                    List of statistics that will only be considered when doing
                    autonomy.
                    """), tuning_filter=FilterTag.EXPERT_MODE, description="""
                If enabled, the sim in this role state will consider ONLY these
                stats when doing autonomy. EX: for the maid, only score
                commodity_maidrole_clean so she doesn't consider doing things
                that she shouldn't care about.
                """), 'only_scored_static_commodities': OptionalTunable(TunableList(TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATIC_COMMODITY), class_restrictions=('StaticCommodity',)), description="""
                    List of statistics that will only be considered when doing
                    autonomy.
                    """), tuning_filter=FilterTag.EXPERT_MODE, description="""
                If enabled, the sim in this role state will consider ONLY these
                static commodities when doing autonomy. EX: for walkbys, only
                consider the ringing the doorbell
                """), 'stat_use_multiplier': TunableMapping(description="""
                List of stats and multiplier to affect their increase-decrease.
                All stats on this list whenever they get modified (e. by a 
                constant modifier on an interaction, an interaction result...)
                will apply the multiplier to their modified values. 
                e. A toilet can get a multiplier to decrease the repair rate
                when its used, for this we would tune the commodity
                brokenness and the multiplier 0.5 (to decrease its effect)
                This tunable multiplier will affect the object statistics
                not the ones for the sims interacting with it.
                """, key_type=TunableReference(description="""
                    The stat the multiplier will apply to.
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=STATISTIC_RESTRICTIONS, pack_safe=True), value_type=TunableTuple(description="""
                    Float value to apply to the statistic whenever its
                    affected.  Greater than 1.0 if you want to increase.
                    Less than 1.0 if you want a decrease (>0.0). 
                    A value of 0 is considered invalid and is skipped.
                    """, multiplier=Tunable(description="""
                        Float value to apply to the statistic whenever its
                        affected.  Greater than 1.0 if you want to increase.
                        Less than 1.0 if you want a decrease (>0.0). 
                        A value of 0 is considered invalid and is skipped.
                        """, tunable_type=float, default=1.0), apply_direction=TunableEnumEntry(description="""
                        Direction on when the multiplier should work on the 
                        statistic.  For example a decrease on an object 
                        brokenness rate, should not increase the time it takes to 
                        repair it.
                        """, tunable_type=StatisticChangeDirection, default=StatisticChangeDirection.BOTH))), 'relationship_multipliers': TunableMapping(description="""
                List of relationship tracks and multiplier to affect their
                increase or decrease of track value. All stats on this list
                whenever they get modified (e. by a constant modifier on an
                interaction, an interaction result...) will apply the
                multiplier to their modified values. e.g. A LTR_Friendship_Main
                can get a multiplier to decrease the relationship decay when
                interacting with someone with a given trait, for this we would
                tune the relationship track LTR_Friendship_Main and the
                multiplier 0.5 (to decrease its effect)
                """, key_type=TunableReference(description="""
                    The Relationship track the multiplier will apply to.
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RelationshipTrack',)), value_type=TunableTuple(description="""
                    Float value to apply to the statistic whenever it's
                    affected.  Greater than 1.0 if you want to increase.
                    Less than 1.0 if you want a decrease (>0.0).
                    """, multiplier=Tunable(tunable_type=float, default=1.0), apply_direction=TunableEnumEntry(description="""
                        Direction on when the multiplier should work on the 
                        statistic.  For example a decrease on an object 
                        brokenness rate, should not increase the time it takes to 
                        repair it.
                        """, tunable_type=StatisticChangeDirection, default=StatisticChangeDirection.BOTH), tests=OptionalTunable(description="""
                        If enabled, only apply the multiplier if the Sim passes 
                        TestSet.
                        """, tunable=TunableTestSet(description="""
                            A series of tests that must pass in order for multiplier to
                            be applied.
                            """)))), 'object_tags_that_override_off_lot_autonomy': TunableList(description="""
                A list of object tags for objects that are always valid to be considered 
                for autonomy regardless of their on-lot or off-lot status.  Note that this 
                will only override off-lot autonomy availability.  It doesn't affect other 
                ways that objects are culled out.  For example, if an object list is passed
                into the autonomy request (like when we're looking at targets of a crafting 
                phase), we only consider the objects in that list.  This won't override that 
                list.
            """, tunable=TunableEnumEntry(tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True)), 'off_lot_autonomy_rule': OptionalTunable(tunable=TunableOffLotAutonomy()), 'override_convergence_value': OptionalTunable(description="""
            If enabled it will set a new convergence value to the tuned
            statistics.  The decay of those statistics will start moving
            toward the new convergence value.
            Convergence value will apply as long as these modifier is active,
            when modifier is removed, convergence value will return to default
            tuned value.
            As a tuning restriction when this modifier gets removed we will 
            reset the convergence to its original value.  This means that we 
            don't support two states at the same time overwriting convergence
            so we should'nt tune multiple convergence overrides on the same 
            object.
            """, tunable=TunableMapping(description="""
                Mapping of statistic to new convergence value.
                """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',)), value_type=Tunable(description="""
                    Value to which the statistic should convert to.
                    """, tunable_type=int, default=0)), disabled_name='Use_default_convergence', enabled_name='Set_new_convergence_value'), 'subject': TunableVariant(description="""
            Specifies to whom this autonomy modifier will apply.
            - Apply to owner: Will apply the modifiers to the object or sim who 
            is triggering the modifier.  
            e.g Buff will apply the modifiers to the sim when he gets the buff.  
            An object will apply the modifiers to itself when it hits a state.
            - Apply to interaction participant:  Will save the modifiers to 
            be only triggered when the object/sim who holds the modifier 
            is on an interaction.  When the interaction starts the the subject
            tuned will get the modifiers during the duration of the interaction. 
            e.g A sim with modifiers to apply on an object will only trigger 
            when the sim is interactin with an object.
            """, apply_on_interaction_to_participant=OptionalTunable(TunableEnumFlags(description="""
                    Subject on which the modifiers should apply.  When this is set
                    it will mean that the autonomy modifiers will trigger on a 
                    subect different than the object where they have been added.
                    e.g. a shower ill have hygiene modifiers that have to affect 
                    the Sim """, enum_type=ParticipantType, default=ParticipantType.Object)), default='apply_to_owner', locked_args={'apply_to_owner': False}), 'suppress_preroll_autonomy': Tunable(description="""
            If checked, sims with this buff will not run preroll autonomy when
            first loading into a lot. This means that when the loading screen
            disappears, they will be standing exactly where they spawned,
            looking like a chump, instead of being somewhere on the lot doing
            a normal-looking activity. As soon as the loading screen disappears,
            all bets are off and autonomy will run normally again.
            """, tunable_type=bool, default=False), 'situation_type_social_score_multiplier': TunableMapping(description="""
                A tunable mapping form situation type to multiplier to apply
                when the target Sim is in a situation of the specified type with
                the actor Sim.
                """, key_type=TunableReference(description="""
                    A reference to the type of situation that both Sims need to
                    be in together in order for the multiplier to be applied.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), pack_safe=True), value_type=Tunable(description="""
                    The multiplier to apply.
                    """, tunable_type=float, default=1)), 'transition_from_sit_posture_penalty': OptionalTunable(description="""
            When enabled causes the Sim to be penalized for transitioning
            from Sit to another posture.
            """, tunable=Tunable(description="""
                The multiplier to apply to the autonomous interaction score
                as a result of the Sim transitioning from sit to something
                else.
                
                This number should be less than one (<1) in order for it to be
                a penalty, otherwise it will be a bonus.
                """, tunable_type=float, default=1.0)), 'supress_outside_objects_if_sun_out': OptionalTunable(description="""
            When enabled, objects on the outside will be suppressed by autonomy
            if the sun is out (i.e. region provides light, it's daytime, 
            and weather isn't too cloudy) and will not be used unless they have
            interactions tagged with 'counts_as_inside'.
            """, tunable=Tunable(description="""
                When checked, outside objects will be suppressed, otherwise
                supression will be canceled.
                Canceling suppression will have a higher priority than an
                active supression, this is to support cases like vampire buffs
                always being suppressed, but when they activate the daywalker
                power, that cancelation of suppression should always have a 
                higher priority. 
                """, tunable_type=bool, default=True)), 'outside_objects_multiplier': OptionalTunable(description="""
            When enabled, objects that are outside will have their interaction 
            scores modified unless they are tagged with 'counts_as_inside'.
            """, tunable=Tunable(description="""
                Amount to multiple the autonomy score by.
                """, tunable_type=float, default=1.0)), 'distance_to_object_score_modifier': OptionalTunable(description="""
            When enabled, objects with the specified tag will have interaction scores
            modified based on the distance to an object of that tag.
            """, tunable=TunableTuple(object_tag=tag.TunableTag(description="""
                    The object tag to measure distance from.
                    """, filter_prefixes=('func',)), distance_to_multiplier_map=TunableList(description="""
                    A mapping of a distance threshold and a multiplier to apply
                    to interactions being scored within that threshold to an object with 
                    the specified tag. 
                    Try and limit this to no more than 2 values.
                    They will be evaluated in order and should be entered in ascending order of distance.
                    """, tunable=TunableTuple(distance_threshold=TunableDistanceSquared(description="""
                            Interactions being scored that are closer than this distance will be 
                            modified by the multiplier.
                            """, default=0.0), multiplier=Tunable(description="""
                            The multiplier to apply beneath the corresponding distance_threshold.
                            """, tunable_type=float, default=1.0)), maxlength=3), outside_threshold_multiplier=Tunable(description="""
                    Multiplier to apply to interactions being scored outside the max threshold distance.
                    """, tunable_type=float, default=1.0))), 'interaction_score_modifier': TunableList(description="""
            A list of score modifications to interactions (specified by list, 
            affordance or tags) to apply when the actor has this autonomy modifier.
            """, tunable=TunableTuple(modifier=Tunable(description="""
                    Multiply score by this amount.
                    """, tunable_type=float, default=1.0), affordances=TunableSet(description="""
                    A list of affordances that will be compared against.
                    """, tunable=TunableReference(services.get_instance_manager(sims4.resources.Types.INTERACTION))), affordance_lists=TunableList(description="""
                    A list of affordance snippets that will be compared against.
                    """, tunable=snippets.TunableAffordanceListReference()), interaction_category_tags=tag.TunableTags(description="""
                    This attribute is used to test for affordances that contain any of the tags in this set.
                    """, filter_prefixes=('interaction',)))), 'prevent_skills_from_being_added': Tunable(description="""
            If enabled, prevents all skills from being added for the duration that
            the autonomy modifier is active. Does not remove preexisting skills
            that already exist on the object. 
            """, tunable_type=bool, default=False)}

    def __init__(self, score_multipliers=None, static_commodity_score_multipliers=None, relationship_score_multiplier_with_buff_on_target=None, provided_affordance_compatibility=None, affordance_compatibility=None, autonomy_constraints=None, super_affordance_suppression_mode=SuperAffordanceSuppression.AUTONOMOUS_ONLY, suppress_self_affordances=False, suppress_preroll_autonomy=False, super_affordance_suppress_on_add=False, locked_stats=None, locked_stats_autosatisfy_on_unlock=None, decay_modifiers=None, statistic_modifiers=None, skill_tag_modifiers=None, commodities_to_add=(), commodities_value_persist_for_travel=False, only_scored_stats=None, only_scored_static_commodities=None, stat_use_multiplier=None, relationship_multipliers=None, object_tags_that_override_off_lot_autonomy=None, off_lot_autonomy_rule=None, override_convergence_value=None, subject=None, exclusive_si=None, decay_modifier_by_category=None, situation_type_social_score_multiplier=None, transition_from_sit_posture_penalty=None, supress_outside_objects_if_sun_out=None, outside_objects_multiplier=None, distance_to_object_score_modifier=None, interaction_score_modifier=None, tested_relationship_score_multipliers=None, prevent_skills_from_being_added=False):
        self._provided_affordance_compatibility = provided_affordance_compatibility
        self._affordance_compatibility = affordance_compatibility
        self._autonomy_constraints = autonomy_constraints
        self._super_affordance_suppression_mode = super_affordance_suppression_mode
        self._suppress_self_affordances = suppress_self_affordances
        self._super_affordance_suppress_on_add = super_affordance_suppress_on_add
        self._score_multipliers = score_multipliers
        self._locked_stats = tuple(set(locked_stats)) if locked_stats is not None else None
        self.autosatisfy_on_unlock = locked_stats_autosatisfy_on_unlock
        self._decay_modifiers = decay_modifiers
        self._decay_modifier_by_category = decay_modifier_by_category
        self._statistic_modifiers = statistic_modifiers
        self._relationship_score_multiplier_with_buff_on_target = relationship_score_multiplier_with_buff_on_target
        self._skill_tag_modifiers = skill_tag_modifiers
        self._commodities_to_add = commodities_to_add
        self._commodities_value_persist_for_travel = commodities_value_persist_for_travel
        self._stat_use_multiplier = stat_use_multiplier
        self._relationship_multipliers = relationship_multipliers
        self._object_tags_that_override_off_lot_autonomy = object_tags_that_override_off_lot_autonomy
        self._off_lot_autonomy_rule = off_lot_autonomy_rule
        self._subject = subject
        self._override_convergence_value = override_convergence_value
        self._exclusive_si = exclusive_si
        self.suppress_preroll_autonomy = suppress_preroll_autonomy
        self._situation_type_social_score_multiplier = situation_type_social_score_multiplier
        self.transition_from_sit_posture_penalty = transition_from_sit_posture_penalty
        self.supress_outside_objects = supress_outside_objects_if_sun_out
        self.outside_objects_multiplier = outside_objects_multiplier
        self.distance_to_object_score_modifier = distance_to_object_score_modifier
        self._interaction_score_modifier = interaction_score_modifier
        self._tested_relationship_score_multipliers = tested_relationship_score_multipliers
        self._prevent_skills_from_being_added = prevent_skills_from_being_added
        self._skill_tag_modifiers = {}
        if skill_tag_modifiers:
            for (skill_tag, skill_tag_modifier) in skill_tag_modifiers.items():
                skill_modifier = SkillTagMultiplier(skill_tag_modifier, StatisticChangeDirection.INCREASE)
                self._skill_tag_modifiers[skill_tag] = skill_modifier
        if static_commodity_score_multipliers:
            if self._score_multipliers is not None:
                self._score_multipliers = FrozenAttributeDict(self._score_multipliers, dict(static_commodity_score_multipliers))
            else:
                self._score_multipliers = static_commodity_score_multipliers
        self._static_commodity_score_multipliers = static_commodity_score_multipliers
        self._only_scored_stat_types = None
        if only_scored_stats is not None:
            self._only_scored_stat_types = []
            self._only_scored_stat_types.extend(only_scored_stats)
        if only_scored_static_commodities is not None:
            if self._only_scored_stat_types is None:
                self._only_scored_stat_types = []
            self._only_scored_stat_types.extend(only_scored_static_commodities)
        super().__init__(GameEffectType.AUTONOMY_MODIFIER)

    def apply_modifier(self, sim_info):
        return sim_info.add_statistic_modifier(self)

    def remove_modifier(self, sim_info, handle):
        sim_info.remove_statistic_modifier(handle)

    def __repr__(self):
        return standard_auto_repr(self)

    @property
    def exclusive_si(self):
        return self._exclusive_si

    def affordance_suppressed(self, sim, aop_or_interaction, user_directed=DEFAULT, check_option=SuppressionCheckOption.PROVIDED_AFFORDANCE_ONLY):
        user_directed = aop_or_interaction.is_user_directed if user_directed is DEFAULT else user_directed
        if not self._suppress_self_affordances and aop_or_interaction.target is sim:
            return False
        affordance = aop_or_interaction.affordance
        if self._provided_affordance_compatibility is None:
            return False
        if user_directed and self._super_affordance_suppression_mode == SuperAffordanceSuppression.AUTONOMOUS_ONLY:
            return False
        if not user_directed and self._super_affordance_suppression_mode == SuperAffordanceSuppression.USER_DIRECTED:
            return False
        if check_option == SuppressionCheckOption.AFFORDANCE_ONLY:
            if self._affordance_compatibility is None or self._affordance_compatibility(affordance):
                return False
            elif self.ALWAYS_WHITELISTED_AFFORDANCES(affordance):
                return False
        elif check_option == SuppressionCheckOption.PROVIDED_AFFORDANCE_ONLY:
            if self._provided_affordance_compatibility(affordance):
                return False
            elif self.ALWAYS_WHITELISTED_AFFORDANCES(affordance):
                return False
        elif (self._affordance_compatibility is None or self._affordance_compatibility(affordance)) and self._provided_affordance_compatibility(affordance):
            return False
        elif self.ALWAYS_WHITELISTED_AFFORDANCES(affordance):
            return False
        if self.ALWAYS_WHITELISTED_AFFORDANCES(affordance):
            return False
        return True

    def locked_stats_gen(self):
        if self._locked_stats is not None:
            yield from self._locked_stats

    def get_score_multiplier(self, stat_type):
        if self._score_multipliers is not None and stat_type in self._score_multipliers:
            return self._score_multipliers[stat_type]
        return 1

    def get_stat_multiplier(self, stat_type, participant_type):
        if self._stat_use_multiplier is None:
            return 1
        elif self._subject == participant_type and stat_type in self._stat_use_multiplier:
            return self._stat_use_multiplier[stat_type].multiplier
        return 1

    @property
    def subject(self):
        return self._subject

    @property
    def statistic_modifiers(self):
        return self._statistic_modifiers

    @property
    def statistic_multipliers(self):
        return self._stat_use_multiplier

    @property
    def relationship_score_multiplier_with_buff_on_target(self):
        return self._relationship_score_multiplier_with_buff_on_target

    @property
    def tested_relationship_score_multipliers(self):
        return self._tested_relationship_score_multipliers

    @property
    def situation_type_social_score_multiplier(self):
        return self._situation_type_social_score_multiplier

    @property
    def relationship_multipliers(self):
        return self._relationship_multipliers

    @property
    def decay_modifiers(self):
        return self._decay_modifiers

    @property
    def decay_modifier_by_category(self):
        return self._decay_modifier_by_category

    @property
    def skill_tag_modifiers(self):
        return self._skill_tag_modifiers

    @property
    def commodities_to_add(self):
        return self._commodities_to_add

    @property
    def commodities_value_persist_for_travel(self):
        return self._commodities_value_persist_for_travel

    @property
    def override_convergence(self):
        return self._override_convergence_value

    @property
    def autonomy_constraints(self):
        return self._autonomy_constraints

    def is_locked(self, stat_type):
        if self._locked_stats is None:
            return False
        return stat_type in self._locked_stats

    def is_scored(self, stat_type):
        if self._only_scored_stat_types is None or stat_type in self._only_scored_stat_types:
            return True
        return False

    @property
    def object_tags_that_override_off_lot_autonomy(self):
        return self._object_tags_that_override_off_lot_autonomy

    @property
    def off_lot_autonomy_rule(self):
        return self._off_lot_autonomy_rule

    @property
    def super_affordance_suppress_on_add(self):
        return self._super_affordance_suppress_on_add

    @property
    def interaction_score_modifier(self):
        return self._interaction_score_modifier

    @property
    def prevent_skills_from_being_added(self):
        return self._prevent_skills_from_being_added

TunableAutonomyModifier = TunableSingletonFactory.create_auto_factory(AutonomyModifier)
UNLIMITED_AUTONOMY_RULE = RestrictedFrozenAttributeDict(rule=OffLotAutonomyRules.UNLIMITED, tolerance=StatisticComponentGlobalTuning.DEFAULT_OFF_LOT_TOLERANCE, radius=StatisticComponentGlobalTuning.DEFAULT_RADIUS_TO_CONSIDER_OFF_LOT_OBJECTS, anchor_tag=None, anchor_buff=None)
DEFAULT_AUTONOMY_RULE = RestrictedFrozenAttributeDict(rule=OffLotAutonomyRules.DEFAULT, tolerance=StatisticComponentGlobalTuning.DEFAULT_OFF_LOT_TOLERANCE, radius=StatisticComponentGlobalTuning.DEFAULT_RADIUS_TO_CONSIDER_OFF_LOT_OBJECTS, anchor_tag=None, anchor_buff=None)
