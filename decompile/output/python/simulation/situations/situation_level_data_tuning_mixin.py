# Decompiled with unpyc3
import services
import sims4
from collections import namedtuple
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableTuple, TunableEnumEntry, TunableRange, TunableResourceKey, TunableReference
from sims4.utils import flexmethod
from situations.situation_types import SituationMedal
logger = sims4.log.Logger('SituationLevelData')

class TunableSituationLevel(TunableTuple):

    def __init__(self, description='A single tunable Situation level.', **kwargs):
        super().__init__(medal=TunableEnumEntry(description="""
                The corresponding medal (Tin, Bronze, etc.) associated with this level.
                """, tunable_type=SituationMedal, default=SituationMedal.TIN), score_delta=TunableRange(description="""
                The amount of score from the previous Situation Level that the
                player need to acquire before the situation is considered in
                this Situation Level.
                """, tunable_type=int, default=30, minimum=0), level_description=TunableLocalizedString(description="""
                Description of situation at level. This message is passed to UI
                whenever we complete the situation.
                """, allow_none=True), reward=TunableReference(description="""
                The Reward received when reaching this level of the Situation.
                To give a specific SituationJobReward for a specific job, 
                you can tune that information at SituationJob's rewards field.
                """, manager=services.get_instance_manager(sims4.resources.Types.REWARD), allow_none=True), audio_sting_on_end=TunableResourceKey(description="""
                The sound to play when a situation ends at this level.
                """, resource_types=(sims4.resources.Types.PROPX,), default=None, allow_none=True), icon=TunableResourceKey(description="""
                Icon that is displayed on the situation UI's progress bar when
                this level has been reached. If left unspecified, icon will
                default to a generic medal icon appropriate for the level.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True), description=description, **kwargs)

class SituationLevelDataTuningMixin:

    @staticmethod
    def _verify_situation_level_tuning(instance_class, tunable_name, source, bronze, challenge_reward_override, gold, silver, tin):
        gold_reward = gold.reward
        if gold_reward is not None and gold_reward.reward_description is None:
            logger.error('Situation "{}" has a Gold tier reward that has no Reward Description tuned. Bronze and Silver are optional, but Gold requires a description.', source, owner='asantos')
        if challenge_reward_override is not None:
            job_reward = challenge_reward_override.rewards[SituationMedal.GOLD]
            reward = job_reward.reward if job_reward is not None else None
            if reward is None or reward.reward_description is None:
                logger.error('For situation {}, Challenge Reward Override was tuned with SituationJob {} but no Gold reward with a reward description was found in the job when it is required for Gold tier.', source, challenge_reward_override)

    INSTANCE_TUNABLES = FACTORY_TUNABLES = {'_level_data': TunableTuple(challenge_reward_override=TunableReference(description="""
                Tune this when it is desired for the string after Challenge Reward to be pulled from the highest reward
                with a reward description tuned on a SituationJob rather than Situation's Level Data. Like Level Data,
                at minimum Gold reward with a reward description must be tuned on the SituationJob.
                """, allow_none=True, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB)), tin=TunableSituationLevel(description="""
                Tuning for the Tin level of this situation.  This level has
                a score delta of 0 as it is considered the default level
                of any situation.
                """, locked_args={'medal': SituationMedal.TIN, 'score_delta': 0}), bronze=TunableSituationLevel(description="""
                Tuning for the Bronze level of this situation.
                """, locked_args={'medal': SituationMedal.BRONZE}), silver=TunableSituationLevel(description="""
                Tuning for the Silver level of this situation.
                """, locked_args={'medal': SituationMedal.SILVER}), gold=TunableSituationLevel(description="""
                Tuning for the Gold level of this situation.
                """, locked_args={'medal': SituationMedal.GOLD}), description="""
                Tuning for the different situation levels and rewards that
                are associated with them.
                """, verify_tunable_callback=_verify_situation_level_tuning)}
    SituationLevel = namedtuple('SituationLevel', ['min_score_threshold', 'level_data'])

    @staticmethod
    def get_aggregated_situation_level_data(level_data):
        result = []
        required_score = level_data.tin.score_delta
        result.append(SituationLevelDataTuningMixin.SituationLevel(required_score, level_data.tin))
        required_score += level_data.bronze.score_delta
        result.append(SituationLevelDataTuningMixin.SituationLevel(required_score, level_data.bronze))
        required_score += level_data.silver.score_delta
        result.append(SituationLevelDataTuningMixin.SituationLevel(required_score, level_data.silver))
        required_score += level_data.gold.score_delta
        result.append(SituationLevelDataTuningMixin.SituationLevel(required_score, level_data.gold))
        return result

    @flexmethod
    def get_level_data(cls, inst, medal:SituationMedal=SituationMedal.TIN):
        inst_or_cls = inst if inst is not None else cls
        if inst_or_cls.situation_level_data is None:
            return
        return inst_or_cls.situation_level_data[medal].level_data

    @flexmethod
    def get_level_min_threshold(cls, inst, medal:SituationMedal=SituationMedal.TIN):
        inst_or_cls = inst if inst is not None else cls
        if inst_or_cls.situation_level_data is None:
            return
        return inst_or_cls.situation_level_data[medal].min_score_threshold

    @flexmethod
    def get_level_icon(cls, inst, medal:SituationMedal=SituationMedal.TIN):
        inst_or_cls = inst if inst is not None else cls
        if inst_or_cls.situation_level_data is None:
            return
        return inst_or_cls.situation_level_data[medal].level_data.icon

