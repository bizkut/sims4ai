# Decompiled with unpyc3
from sims.fixup.sim_info_appearance_fixup_action import _SimInfoAppearanceFixupAction
from sims.fixup.sim_info_career_fixup_action import _SimInfoCareerFixupAction
from sims.fixup.sim_info_developmental_milestone_ops_fixup_action import _SimInfoDevelopmentalMilestoneOpsFixupAction
from sims.fixup.sim_info_fixup_action import SimInfoFixupActionTiming
from sims.fixup.sim_info_outfit_fixup_actions import _SimInfoOutfitTransferFixupAction, _SimInfoRandomizeOutfitFixupAction
from sims.fixup.sim_info_perk_fixup_action import _SimInfoPerkFixupAction
from sims.fixup.sim_info_secrets_fixup_action import _SimInfoSecretsFixupAction
from sims.fixup.sim_info_skill_fixup_action import _SimInfoSkillFixupAction
from sims.fixup.sim_info_unlock_fixup_action import _SimInfoUnlockFixupAction
from sims.fixup.sim_info_favorites_fixup_action import _SimInfoFavoritesFixupAction
from sims.fixup.sim_info_statistic_ops_fixup_action import _SimInfoStatisticOpsFixupAction
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableList, TunableEnumEntry, TunableVariant
from sims4.tuning.tunable_base import GroupNames
import services

class SimInfoFixup(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.SIM_INFO_FIXUP)):
    INSTANCE_TUNABLES = {'sim_info_fixup_actions': TunableList(description="""
            A list of fixup actions which will be performed on a sim_info with
            this sim_info_fixup in fixup tracker
            """, tunable=TunableVariant(career_fixup_action=_SimInfoCareerFixupAction.TunableFactory(description="""
                    A fix up action to set a career with a specific level.
                    """), skill_fixup_action=_SimInfoSkillFixupAction.TunableFactory(description="""
                    A fix up action to set a skill with a specific level.
                    """), unlock_fixup_action=_SimInfoUnlockFixupAction.TunableFactory(description="""
                    A fix up action to unlock certain things for a Sim
                    """), perk_fixup_action=_SimInfoPerkFixupAction.TunableFactory(description="""
                    A fix up action to grant perks to a Sim. It checks perk required
                    unlock tuning and unlocks prerequisite perks first.
                    """), outfit_transfer_fixup_action=_SimInfoOutfitTransferFixupAction.TunableFactory(description="""
                    SimInfoFixupAction to move outfits between categories for a Sim.
                    """), outfit_randomization_fixup_action=_SimInfoRandomizeOutfitFixupAction.TunableFactory(description="""
                    SimInfoFixupAction to randomize an outfit category for a Sim.
                    """), appearance_fixup_action=_SimInfoAppearanceFixupAction.TunableFactory(description="""
                    SimInfoAppearanceFixupAction to modify the appearance of a Sim.
                    """), favorites_fixup_action=_SimInfoFavoritesFixupAction.TunableFactory(description="""
                    SimFavoritesFixupAction to modify the favorites of a Sim.
                    """), statistic_ops_fixup_action=_SimInfoStatisticOpsFixupAction.TunableFactory(description="""
                    SimInfoStatisticsFixupAction to run statistics ops on a Sim.
                    """), developmental_milestone_ops_fixup_action=_SimInfoDevelopmentalMilestoneOpsFixupAction.TunableFactory(description="""
                    SimInfoDevelopmentalMilestoneFixupAction to run DevelopmentalMilestone State Change ops on a Sim.
                    """), secrets_fixup_action=_SimInfoSecretsFixupAction.TunableFactory(description="""
                    SimInfoSecretsFixupAction to add secret on a Sim and optionally to complicit sim.
                    """), default='career_fixup_action'), tuning_group=GroupNames.SPECIAL_CASES), 'sim_info_fixup_actions_timing': TunableEnumEntry(description="""
            We use this tuning to define when to apply sim info fixups.
            Please be sure you consult a GPE whenever you are creating fixup tuning.
            """, tunable_type=SimInfoFixupActionTiming, default=SimInfoFixupActionTiming.ON_FIRST_SIMINFO_LOAD, tuning_group=GroupNames.SPECIAL_CASES)}

    @classmethod
    def should_apply_fixup_actions(cls, fixup_source):
        if cls.sim_info_fixup_actions_timing == fixup_source:
            return True
        return False

    @classmethod
    def apply_fixup_actions(cls, sim_info):
        for fixup_action in cls.sim_info_fixup_actions:
            fixup_action.fixup_guid = cls.guid
            fixup_action(sim_info)

