# Decompiled with unpyc3
from relationships.cross_age_tuning import CrossAgeTuningSnippet
from sims.global_gender_preference_tuning import GenderPreferenceType
from sims4.tuning.tunable import Tunable, TunableMapping, TunableReference, TunableSet, OptionalTunable, TunableTuple, TunableInterval, TunableSimMinute, TunableEnumEntry
from sims4.tuning.tunable_base import GroupNames
import services
import sims4.log
import sims4.resources
logger = sims4.log.Logger('ContentScoreMixin', default_owner='msantander')

class ContentScoreMixin:
    INSTANCE_TUNABLES = {'content_score': OptionalTunable(description="""
            If enabled, the interaction will be scored.
            Otherwise, scoring will be ignored.
            """, tunable=TunableTuple(base_score=Tunable(description=""" 
                    Base score when determining the content set value of any interaction. 
                    This is the base value used before any modification to content score.
            
                    Modification to the content score for this interaction can come from
                    topics and moods.
            
                    USAGE: If you would like this mixer to more likely show up no
                    matter the topic and mood ons the sims tune this value higher.
                                            
                    Formula being used to determine the autonomy score is Score =
                    Avg(Uc, Ucs) * W * SW, Where Uc is the commodity score, Ucs is the
                    content set score, W is the weight tuned the on mixer, and SW is
                    the weight tuned on the super interaction.
                    """, tuning_group=GroupNames.AUTONOMY, tunable_type=int, default=0), social_context_preference=TunableMapping(description="""
                    A mapping of social contexts that will adjust the content score for
                    this interaction. This is used conjunction with base_score.
                    """, tuning_group=GroupNames.AUTONOMY, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('SocialContextBit',), pack_safe=True), value_type=Tunable(tunable_type=float, default=0)), relationship_bit_preference=TunableMapping(description="""
                    A mapping of relationship bits that will adjust the content score
                    for this interaction. This is used conjunction with
                    base_score.
                    """, tuning_group=GroupNames.AUTONOMY, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',), pack_safe=True), value_type=Tunable(tunable_type=float, default=0)), relationship_bit_collection_preference=TunableMapping(description="""
                    A mapping of relationship bit collections that will adjust the content score
                    for this interaction. This is used conjunction with
                    base_score.
                    
                    The distinction between this and relationship_bit_preference is that
                    this is specifically meant to support relationship bit collections, and 
                    relationship_bit_preference is for individual bits.
                    """, tuning_group=GroupNames.AUTONOMY, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), value_type=Tunable(tunable_type=float, default=0)), trait_preference=TunableMapping(description="""
                    A mapping of traits that will adjust the content score for
                    this interaction. This is used conjunction with base_score.
                    """, tuning_group=GroupNames.AUTONOMY, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True), value_type=Tunable(tunable_type=float, default=0)), buff_preference=TunableMapping(description="""
                    A mapping of buffs that will adjust the content score for
                    this interaction. This is used in conjunction with base_score.
                    """, tuning_group=GroupNames.AUTONOMY, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True), value_type=Tunable(tunable_type=float, default=0)), buff_target_preference=TunableMapping(description="""
                    A mapping of buffs on the target that will adjust the 
                    content score for this interaction. This is used in conjunction 
                    with base_score.
                    Preferably, this will be combined with buff_preference
                    and merged with a participant type.
                    """, tuning_group=GroupNames.AUTONOMY, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True), value_type=Tunable(tunable_type=float, default=0)), test_gender_preference=OptionalTunable(description="""
                    If this is set, a gender preference test will be run between 
                    the actor and target sims. If it fails, the social score will be
                    modified by a large negative penalty tuned with the tunable:
                    GENDER_PREF_CONTENT_SCORE_PENALTY
                    """, tunable=TunableTuple(gender_preference_type=TunableEnumEntry(description="""
                            Preference type to check compatibility with.
                            """, tunable_type=GenderPreferenceType, default=GenderPreferenceType.ROMANTIC), consider_exploration=Tunable(description="""
                            Whether we should consider whether the sim is exploring
                            their sexual orientation. Only applicable to romantic preference.
                            If checked, the sim will accept sims that don't match their
                            current romantic preferences as long as they're exploring.
                            If unchecked, the sim will adhere to their strict romantic 
                            preference.
                            Note that if they are not exploring, the content score
                            will be modified equally whether this is checked or not.
                            """, tunable_type=bool, default=False)), tuning_group=GroupNames.AUTONOMY), topic_preferences=TunableSet(description=""" 
                    A set of topics that will increase the content score for this 
                    interaction.  If a sim has a topic that exist in this
                    set, a value tuned in that topic will increase the content
                    score.  This is used conjunction with base_score.
                    """, tunable=TunableReference(description="""
                        The Topic this interaction gets bonus score for. Amount of
                        score is tuned on the Topic.
                        """, manager=services.get_instance_manager(sims4.resources.Types.TOPIC)), tuning_group=GroupNames.AUTONOMY), mood_preference=TunableMapping(description="""
                    A mapping of moods that will adjust the content score for this 
                    interaction.  If sim's mood exist in this mapping, the
                    value mapped to mood will add to the content score.  This is
                    used conjunction with base_score.
                    """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.MOOD)), value_type=Tunable(tunable_type=float, default=0), tuning_group=GroupNames.AUTONOMY), front_page_cooldown=OptionalTunable(description="""
                    If Enabled, when you run this mixer, it will get a penalty
                    applied to the front page score of this interaction for a tunable
                    amount of time. If The interaction is run more than once, the
                    cooldown will be re-applied, and the penalty will stack making
                    the mixer less likely to be on the front page as you execute it
                    more.
                    """, tunable=TunableTuple(interval=TunableInterval(description="""
                            Time in minutes until the penalty on the front page score
                            expires.
                            """, tunable_type=TunableSimMinute, default_lower=1, default_upper=1, minimum=0), penalty=Tunable(description="""
                            For the duration of the tuned interval, this penalty
                            will be applied to the score used to determine which
                            interactions are visible on the front page of the pie
                            menu. The higher this number, the less likely it will
                            be to see the interaction at the top level.
                            """, tunable_type=int, default=0)), tuning_group=GroupNames.AUTONOMY), cross_age_preferences=OptionalTunable(description="""
                    If Enabled allows support for a reference to cross-age scoring
                    multipliers.
                    """, tunable=CrossAgeTuningSnippet()), active_career_assignments=TunableMapping(description="""
                    A mapping of active career assignments that will adjust the content score for
                    this interaction. This is used conjunction with base_score.
                    """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions='AspirationAssignment', pack_safe=True), value_type=Tunable(tunable_type=float, default=0), tuning_group=GroupNames.AUTONOMY)), enabled_by_default=True)}

    @classmethod
    def get_base_content_set_score(cls, **kwargs):
        return cls.content_score.base_score

    @classmethod
    def get_content_score(cls, sim, resolver, internal_aops, gsi_logging=None, **kwargs):
        if cls.content_score is None:
            return 0
        base_score = cls.get_base_content_set_score(**kwargs)
        if sim is None:
            logger.error('Sim is None when trying to get content score for {}', cls)
            return base_score
        buff_score_adjustment = sim.get_actor_scoring_modifier(cls, resolver)
        topic_score = sum(topic.score_for_sim(sim) for topic in cls.content_score.topic_preferences)
        score_modifier = sum(cls.get_score_modifier(sim, internal_aop.target) for internal_aop in internal_aops)
        front_page_cooldown_penalty = sim.get_front_page_penalty(cls)
        club_service = services.get_club_service()
        if club_service is not None:
            club_rules_modifier = sum(club_service.get_front_page_bonus_for_mixer(sim.sim_info, aop) for aop in internal_aops)
        else:
            club_rules_modifier = 0
        total_score = base_score + buff_score_adjustment + topic_score + score_modifier + front_page_cooldown_penalty + club_rules_modifier
        if gsi_logging is not None:
            if cls not in gsi_logging:
                gsi_logging[cls] = {}
            gsi_logging[cls]['scored_aop'] = str(cls)
            gsi_logging[cls]['base_score'] = base_score
            gsi_logging[cls]['buff_score_adjustment'] = buff_score_adjustment
            gsi_logging[cls]['topic_score'] = topic_score
            gsi_logging[cls]['score_modifier'] = score_modifier
            gsi_logging[cls]['total_score'] = total_score
        return total_score

