# Decompiled with unpyc3
import services
import sims4
from event_testing.tests import TunableTestSet
from relationships.relationship_track import RelationshipTrack
from relationships.relationship_enums import SentimentType
from relationships.relationship_enums import SentimentSignType
from relationships.relationship_enums import RelationshipTrackType
from relationships.tunable import SentimentRelationshipTrackData
from sims.sim_info_types import Age
from sims4.localization import TunableLocalizedString
from sims4.tuning.instances import lock_instance_tunables
from sims4.tuning.tunable import TunableList, TunableEnumEntry, OptionalTunable, TunableRange, Tunable, TunableReference, TunableMapping, TunableTuple
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import classproperty
from tunable_multiplier import TunableMultiplier

class SentimentTrack(RelationshipTrack):
    INSTANCE_TUNABLES = {'duration': TunableEnumEntry(description="""
            The duration of this sentiment. Must be either long or short type.  
            """, tunable_type=SentimentType, default=SentimentType.INVALID, invalid_enums=(SentimentType.INVALID,)), 'sign': TunableEnumEntry(description="""
            The sign of this sentiment. Must be either positive or negative 
            type.  
            """, tunable_type=SentimentSignType, default=SentimentSignType.INVALID, invalid_enums=(SentimentType.INVALID,)), 'archetype_name': TunableLocalizedString(description="""
            The localized archetype name for this sentiment.
            Eg: hurt/ecstatic/glad  
            """), 'loot_on_proximity': TunableList(description="""
            A list of loot actions that will be applied to the subject Sim if 
            the subject sim comes in proximity of the target sim, and the 
            subject sim is not in a cooldown period for the target sim.
            Resolver Participants:
            actor - sim owning the sentiment
            target - target of the sentiment
            """, tunable=TunableReference(description="""
                A loot action applied to the subject Sim.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), tuning_group=GroupNames.SENTIMENT_LOOT)), 'proximity_loot_chance_weight': TunableMultiplier.TunableFactory(description="""
            The random weight for this loot to be applied when in proximity of 
            a sim that this sim has a sentiment towards.
            Resolver Participants:
            actor - sim owning the sentiment
            target - target of the sentiment
            """, tuning_group=GroupNames.SENTIMENT_LOOT), 'long_term_priority': OptionalTunable(description="""
            Priority for long term sentiments.
            Long term sentiment with higher priority will always replace
            existing sentiment with lower (or No) priority.
            Long term sentiment with lower (or No) priority will only
            replace existing sentiment with higher priority if existing sentiments
            remaining duration is shorter than the long term priority value threshold
            in sentiment track tracker module tuning.
            
            (NOte: 0 priority beats No priority)
            """, tunable=TunableRange(tunable_type=int, default=0, minimum=0)), 'should_proximity_loot_include_bassinet': Tunable(description="""
            If True, we will apply the proximity loot if target sim is a bassinet.
            If False, we won't apply the proximity loot if target sim is a bassinet.
            
            For example, we want to set this to True on sentimentTrack_Bitter_ST_SiblingJealousy,
            so the sim will feel jealousy when near the bassinet baby.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SENTIMENT_LOOT), 'age_up_map': TunableMapping(description="""
            Mapping for an owned sentiment to run tests and transform to another sentiment on age up
            """, key_type=TunableEnumEntry(description="""
                On a Sim Aging up to this age, this sentiment will try and transform
                """, tunable_type=Age, default=Age.CHILD), value_type=TunableList(description="""
                Set of tests and sentiment that will be tested on age up to replace this Sentiment.
                Only the first success will proceed.
                """, tunable=TunableTuple(description="""
                    Sets of tests to a Sentiment, if the tests pass the sentiment will be changed
                    """, tests=TunableTestSet(description="""
                        Tests to run before we change to the tuned Sentiment
                        """), new_sentiment=TunableReference(description="""
                        The sentiment that will replace this one, if the tests pass
                        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)))))}

    @classproperty
    def track_type(cls):
        return RelationshipTrackType.SENTIMENT

    def build_single_relationship_track_proto(self, relationship_track_update):
        super().build_single_relationship_track_proto(relationship_track_update)
        relationship_track_update.track_type = RelationshipTrackType.SENTIMENT
        relationship_track_update.sign_type = self.sign
        relationship_track_update.duration_type = self.duration
        relationship_track_update.archetype_name = self.archetype_name

lock_instance_tunables(SentimentTrack, bit_data_tuning=SentimentRelationshipTrackData, _add_bit_on_threshold=None, display_priority=1)
