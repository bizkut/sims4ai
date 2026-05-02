# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from filters.tunable import BaseFilterTerm, List
import collections
import random
from event_testing.resolver import DoubleSimResolver
from filters.zone_modifier_based_filter_terms import TunableZoneModifierBasedFilterTermsSnippet
from filters.location_based_filter_terms import TunableLocationBasedFilterTermsSnippet
from filters.tunable import TunableSimFilter
from interactions import ParticipantType
from interactions.utils.localization_tokens import LocalizationTokens
from interactions.utils.success_chance import SuccessChance
from interactions.utils.tunable import SetGoodbyeNotificationElement, TunableCustomSimFilter
from interactions.priority import Priority
from sims.outfits.outfit_enums import OutfitChangeReason, DefaultOutfitPriority, BodyType, OutfitCategory
from sims.outfits.outfit_generator import TunableOutfitGeneratorReference
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory
from sims4.random import weighted_random_item
from sims4.tuning.instances import HashedTunedInstanceMetaclass, TuningClassMixin
from sims4.tuning.tunable import TunableInterval, TunableList, TunableResourceKey, TunableReference, Tunable, TunableMapping, TunableSet, TunableEnumEntry, TunableTuple, OptionalTunable, TunableSimMinute, AutoFactoryInit, HasTunableSingletonFactory, TunableRange, TunableEnumWithFilter, TunableVariant, TunablePercent
from sims4.tuning.tunable_base import ExportModes, GroupNames, FilterTag
from sims4.utils import blueprintmethod
from singletons import DEFAULT
from situations.bouncer.bouncer_types import BouncerRequestPriority
from situations.situation_types import SituationMedal, SituationCommonBlacklistCategory
from statistics.statistic_ops import TunableStatisticChange
from tag import Tag, SPAWN_PREFIX
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
from venues.venue_object_test import TunableVenueObject
from world.spawn_actions import TunableSpawnActionVariant
from world.spawn_point import SpawnPointOption
import clock
import enum
import event_testing.test_variants
import event_testing.tests_with_data
from event_testing.tests import TunableTestSetWithTooltip
import interactions.base.super_interaction
import objects.object_tests
import services
import sims4.log
import sims4.resources
import situations.situation_types
logger = sims4.log.Logger('Situations')
AutoPopulateInterval = collections.namedtuple('AutoPopulateInterval', ['min', 'max'])

class JobChurnOperation(enum.Int, export=False):
    DO_NOTHING = 0
    ADD_SIM = 1
    REMOVE_SIM = 2

class JobLootTargetChoice(enum.Int):
    RANDOM_SIM = 0
    ALL_SIMS_IN_JOB = 2

class SituationJobChurn(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'min_duration': TunableSimMinute(description="""
                Minimum amount of time a sim in this job will stay before they
                might be churned out.
                """, default=60), 'auto_populate_by_time_of_day': TunableMapping(description="""
                Each entry in the map has two columns.
                The first column is the hour of the day (0-24) 
                that this entry begins to control the number of sims in the job.
                The second column is the minimum and maximum desired number
                of sims.
                The entry with starting hour that is closest to, but before
                the current hour will be chosen.
                
                Given this tuning: 
                    beginning_hour        desired_population
                    6                     1-3
                    10                    3-5
                    14                    5-7
                    20                    7-9
                    
                if the hour is 11, beginning_hour will be 10 and desired is 3-5.
                if the hour is 19, beginning_hour will be 14 and desired is 5-7.
                if the hour is 23, beginning_hour will be 20 and desired is 7-9.
                if the hour is 2, beginning_hour will be 20 and desired is 7-9. (uses 20 tuning because it is not 6 yet)
                
                The entries will be automatically sorted by time on load, so you
                don't have to put them in order (but that would be nutty)
                """, key_type=Tunable(tunable_type=int, default=0), value_type=TunableInterval(tunable_type=int, default_lower=0, default_upper=0), key_name='beginning_hour', value_name='desired_population'), 'chance_to_add_or_remove_sim': TunableRange(description="""
                Periodically the churn system will re-evaluate the number of sims
                currently in the job. If the number of sims is above or below
                the range it will add/remove one sim as appropriate. 
                If the number of sims is within the tuned
                range it will roll the dice to determine what it should do:
                    nothing
                    add a sim
                    remove a sim
                    
                The chance tuned here (1-100) is the chance that it will do
                something (add/remove), as opposed to nothing. 
                
                When it is going to do something, the determination of 
                whether to add or remove is roughly 50/50 with additional
                checks to stay within the range of desired sims and respect the
                min duration.
                """, tunable_type=int, default=20, minimum=0, maximum=100)}

    def get_auto_populate_interval(self, time_of_day=None):
        if not self.auto_populate_by_time_of_day:
            return AutoPopulateInterval(min=0, max=0)
        if time_of_day is None:
            time_of_day = services.time_service().sim_now
        auto_populate = []
        for (beginning_hour, interval) in self.auto_populate_by_time_of_day.items():
            auto_populate.append((beginning_hour, interval))
        auto_populate.sort(key=lambda entry: entry[0])
        hour_of_day = time_of_day.hour()
        entry = auto_populate[-1]
        interval = AutoPopulateInterval(min=entry[1].lower_bound, max=entry[1].upper_bound)
        for entry in auto_populate:
            if entry[0] <= hour_of_day:
                interval = AutoPopulateInterval(min=entry[1].lower_bound, max=entry[1].upper_bound)
            else:
                break
        return interval

class SituationJobShifts(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'shift_times_and_staffing': TunableMapping(description="""
                Each entry in the map has two columns.
                The first column is the hour of the day (0-24) 
                that this shift starts.
                The second column is the number of sims in that shift.
                The entry with starting hour that is closest to, but before
                the current hour will be chosen.
                
                Given this tuning: 
                    beginning_hour        staffing
                    2                     0
                    6                     1
                    14                    2
                    20                    2
                    
                2am is a shift change that sends everybody home
                6am is a shift change that brings in 1 employee
                2pm is a shift change that sends the current employee home and brings in 2 new ones.
                8pm is a shift change that sends the 2 employees home and brings in 2 new ones. 
                
                The entries will be automatically sorted by time at runtime.
                """, key_type=Tunable(tunable_type=int, default=0), value_type=Tunable(tunable_type=int, default=0), key_name='beginning_hour', value_name='staffing')}

    def get_sorted_shift_times(self):
        staffing = []
        for (beginning_hour, number) in self.shift_times_and_staffing.items():
            staffing.append((beginning_hour, number))
        staffing.sort(key=lambda entry: entry[0])
        return staffing

    def get_shift_staffing(self, time_of_day=None):
        if not self.shift_times_and_staffing:
            return 0
        if time_of_day is None:
            time_of_day = services.time_service().sim_now
        staffing_times = self.get_sorted_shift_times()
        hour_of_day = time_of_day.hour()
        entry = staffing_times[-1]
        number_of_sims = entry[1]
        for entry in staffing_times:
            if entry[0] <= hour_of_day:
                number_of_sims = entry[1]
            else:
                break
        return number_of_sims

    def get_time_span_to_next_shift_time(self):
        if not self.shift_times_and_staffing:
            return
        sorted_times = self.get_sorted_shift_times()
        next_shift_hour = sorted_times[0][0]
        now = services.time_service().sim_now
        now_hour = now.hour()
        for (shift_hour, _) in sorted_times:
            if shift_hour > now_hour:
                next_shift_hour = shift_hour
                break
        time_span_until = clock.time_until_hour_of_day(now, next_shift_hour)
        return time_span_until

class SituationJobReward(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'reward': TunableReference(description="""
                Reward to give when completing this job. Actor is the sim with the job.
                Target, if any, is determined by the loot_target field.
                """, manager=services.get_instance_manager(sims4.resources.Types.REWARD), allow_none=True), 'loot': TunableList(description="""
                List of loots to give when completing this job. Actor is the sim with the job.
                Target, if any, is determined by the loot_target field.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_target': OptionalTunable(description="""
                If enabled then we will use the tuned situation job to pick a target
                sim (or sims) in the owning situation with that job to be the target
                of the loot operation. The loot_target_choice field will determine
                wheter we apply the loot to a single target (chosen at random) or all
                the sims in the given job.
                """, tunable=TunableReference(description="""
                    The situation job that will be used to find a sim in the
                    owning situation to be the target sim.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB))), 'loot_target_choice': TunableEnumEntry(description="""
                Behavior of how loot is distributed if there are multiple target sims.
                """, tunable_type=JobLootTargetChoice, default=JobLootTargetChoice.RANDOM_SIM)}

    def _apply_loot(self, sim, situation):
        if self.loot_target_choice == JobLootTargetChoice.RANDOM_SIM:
            target_sim_info = None
            if self.loot_target is not None:
                possible_sims = list(situation.all_sims_in_job_gen(self.loot_target))
                if possible_sims:
                    target_sim_info = random.choice(possible_sims)
                if target_sim_info is None:
                    return
            resolver = DoubleSimResolver(sim.sim_info, target_sim_info)
            for loot_entry in self.loot:
                if loot_entry is not None:
                    loot_entry.apply_to_resolver(resolver)
        elif self.loot_target_choice == JobLootTargetChoice.ALL_SIMS_IN_JOB and self.loot_target is not None:
            for target_sim_info in situation.all_sims_in_job_gen(self.loot_target):
                resolver = DoubleSimResolver(sim.sim_info, target_sim_info)
                for loot_entry in self.loot:
                    if loot_entry is not None:
                        loot_entry.apply_to_resolver(resolver)

    def _apply_reward(self, sim):
        self.reward.give_reward(sim.sim_info)

    def apply(self, sim, situation):
        if self.loot is not None:
            self._apply_loot(sim, situation)
        if self.reward is not None:
            self._apply_reward(sim)

class SituationJob(TuningClassMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB)):
    _job_to_weighted_spawn_action_list = None

    @staticmethod
    def _cache_job_to_spawn_action_map(*args):
        if SituationJob._job_to_weighted_spawn_action_list is not None:
            return
        SituationJob._job_to_weighted_spawn_action_list = {}
        for alt_behavior in SituationJob.ALTERNATIVE_SPAWN_BEHAVIOR.alternative_spawn_behaviors:
            if not alt_behavior.spawn_action_list:
                continue
            for job in alt_behavior.whitelist:
                if job not in SituationJob._job_to_weighted_spawn_action_list:
                    SituationJob._job_to_weighted_spawn_action_list[job] = []
                weighted_spawn_action_list = SituationJob._job_to_weighted_spawn_action_list[job]
                for action in alt_behavior.spawn_action_list:
                    weighted_action = (action.weight, action.spawn_action)
                    weighted_spawn_action_list.append(weighted_action)

    CHANGE_OUTFIT_INTERACTION = TunableReference(description="""
        A reference that should be tuned to an interaction that will just set
        sim to their default outfit.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',))
    BLACKLIST_FROM_ALL_JOBS_TAG = TunableEnumEntry(description="""
        The tag that is used to blacklist sims from all job types.
        """, tunable_type=Tag, default=Tag.INVALID)
    ALTERNATIVE_SPAWN_BEHAVIOR = TunableTuple(chance_of_using_instance_spawn_action=TunablePercent(description="""
            The percent chance to use the instance defined spawn_action as 
            opposed to an alternative spawn action defined here.
            """, default=90), alternative_spawn_behaviors=TunableList(description="""
            A list of (whitelist, spawn_action_list) pairs. The whitelist 
            defines which situation jobs are allowed to run spawn actions from 
            the spawn action list.
            """, tunable=TunableTuple(whitelist=TunableList(description="""
                    The situation jobs which are allowed to run spawn actions
                    from the spawn action list.
                    """, tunable=TunableReference(description="""
                        A situation job.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), pack_safe=True)), spawn_action_list=TunableList(description="""
                    The list of (spawn_action, weight) pairs.
                    """, tunable=TunableTuple(spawn_action=TunableSpawnActionVariant(description="""
                            A spawn action.
                            """, list_pack_safe=True), weight=Tunable(description="""
                            The chance that this spawn action will be chosen
                            relative to other alternative spawn actions that
                            are available for a given situation job.
                            """, tunable_type=float, default=1)))), callback=_cache_job_to_spawn_action_map))
    INSTANCE_TUNABLES = {'display_name': TunableLocalizedString(description="""
                Localized name of this job. This name is displayed in the situation
                creation UI where the player is making selection of sims that belong
                to a specific job. E.g. \"Guest\", \"Bride or Groom\", \"Bartender\".
                
                Whenever you add a display name, evaluate whether your design 
                needs or calls out for a tooltip_name.
                """, allow_none=True, tuning_group=GroupNames.UI), 'tooltip_name': TunableLocalizedStringFactory(description="""
                Localized name of this job that is displayed when the player hovers
                on the sim while the situation is in progress. If this field is absent, 
                there will be no tooltip on the sim.
                
                This helps distinguish the cases where we want to display \"Bride or Groom\" 
                in the situation creation UI but only \"Bride\" or \"Groom\" on the 
                sim's tooltip when the player is playing with the situation.
                """, allow_none=True, tuning_group=GroupNames.UI), 'tooltip_name_priority': TunableEnumEntry(description="""
            Priority of the tooltip display name. Higher priority will always be displayed, 
            choosing the last one added from the highest available priority.
            """, tunable_type=Priority, default=Priority.Low, tuning_group=GroupNames.UI), 'user_facing_sim_headline_display_override': Tunable(description="""
                If checked then the sim headline will be displayed on sims with
                this job even if that sim isn't part of a user facing
                situation.
                
                Ex: Active Careers where we want to show the jobs of patients,
                co-workers, and the like but they aren't actually part of the
                user facing active career sitaution.
                """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'tooltip_name_text_tokens': LocalizationTokens.TunableFactory(description="""
                Localization tokens to be passed into 'tooltip_name'.
                For example, you could use a participant or you could also pass
                in statistic and commodity values
                """, tuning_group=GroupNames.UI), 'icon': TunableResourceKey(description="""
                Icon to be displayed for the job of the Sim
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, tuning_group=GroupNames.UI), 'job_description': TunableLocalizedString(description="""
                Localized description of this job
                """, allow_none=True, tuning_group=GroupNames.UI), 'sim_auto_invite': TunableInterval(description="""
                On situation start it will select a random number of sims in this interval.
                It will automatically add npcs to the situation so that it has at least
                that many sims in this job including those the player
                invites/hires. If the player invites/hires more than the auto
                invite number, no npcs will be automatically added.
                
                Auto invite sims are considered to be invited, so they will be
                spawned for invite only situations too. For player initiated
                situations you probably want to set this 0. It is really meant
                for commercial venues.
                
                You can use Churn tuning on this job if you want the number of
                sims to vary over time. Churn tuning will override this one.
                
                For example, an ambient bar situation would have a high auto
                invite number for the customer job because we want many sims in
                the bar but the player doesn't invite or hire anybody for an
                ambient situation.
                
                A date would have 0 for this for all jobs because the situation
                would never spawn anybody to fill jobs, the player would have
                to invite them all.
                """, tunable_type=int, default_lower=0, default_upper=0, minimum=0, tuning_group=GroupNames.SIM_AUTO_INVITE), 'sim_auto_invite_allow_instanced_sim': Tunable(description="""
                If checked will allow instanced sims to be assigned this job
                to fulfill auto invite spots instead of forcing the spawning
                of new sims.
                
                NOTE: YOU PROBABLY WANT TO LEAVE THIS AS UNCHECKED.  PLEASE
                CONSULT A GPE IF YOU PLAN ON TUNING IT.
                """, tunable_type=bool, default=False, tuning_group=GroupNames.SIM_AUTO_INVITE), 'accept_looking_for_more_work': Tunable(description="""
                If checked will allow instanced Sims to be assigned this job
                if those Sims have declared themselves to be looking for new
                work.  This will overrule any exclusivity rules in place.
                
                NOTE: YOU PROBABLY WANT TO LEAVE THIS AS UNCHECKED.  PLEASE
                CONSULT A GPE IF YOU PLAN ON TUNING IT.
                """, tunable_type=bool, default=False, tuning_group=GroupNames.SIM_AUTO_INVITE), 'sim_auto_invite_allow_priority': TunableEnumEntry(description="""
                The Bouncer Request Priority that will be used to auto invite
                Sims into this situation.
                
                Event Auto Fill: This should only be used for user facing
                situations.
                
                Venue Required: Use this for Venue Employees that you want to
                make sure stay on the lot and don't get pulled into club
                gatherings or festivals.
                
                Background High: Use this for important background events such
                as Club Gatherings or Festivals.
                
                Background Medium: Use this for regular on lot background
                activities such as bar patrons.
                
                Background Low: Use this for regular open street background
                activities such as walkbys.
                """, tunable_type=BouncerRequestPriority, default=BouncerRequestPriority.EVENT_AUTO_FILL, invalid_enums=(BouncerRequestPriority.GAME_BREAKER, BouncerRequestPriority.EVENT_DEFAULT_JOB, BouncerRequestPriority.EVENT_VIP, BouncerRequestPriority.EVENT_HOSTING), tuning_group=GroupNames.SIM_AUTO_INVITE), 'sim_auto_invite_use_common_blacklists_on_instanced_sims': Tunable(description="""
                If checked and auto invite allows the usage of instanced Sims
                we will allow apply the common blacklists when selecting Sims
                to fill these roles.
                """, tunable_type=bool, default=False, tuning_group=GroupNames.SIM_AUTO_INVITE), 'sim_count': TunableInterval(description="""
                The number of Sims the player is allowed to invite or hire for
                this job.  The lower bound is the required number of sims, the
                upper bound is the maximum.
                
                This only affects what the player can do in the Plan an Event UI.
                It has no affect while the situation is running.
                """, tunable_type=int, default_lower=1, default_upper=1, minimum=0), 'churn': OptionalTunable(description="""!!!DEPRECATED!!!
                Please use zone director functionality to provide the same
                results.
            
                If enabled, produces churn or turnover
                in the sims holding this job. Periodically sims in the job will leave
                the lot and other sims will come to fill the job. 
                
                When a situation is first started it will automatically invite a
                number of sims appropriate for the time of day. This supercedes
                sim_auto_invite.
                
                This is primarily for commercial venue customers.
                This is NOT compatible with Sim Shifts.
                """, tunable=SituationJobChurn.TunableFactory(), display_name='Sim Churn', tuning_group=GroupNames.DEPRECATED), 'sim_shifts': OptionalTunable(description="""!!!DEPRECATED!!!
                Please use zone director functionality to provide the same
                results.
                
                If enabled, creates shifts of
                sims who replace the sims currently in the job.
                
                When a situation is first started it will automatically invite a
                number of sims appropriate for the time of day. This supercedes
                sim_auto_invite.
                
                This is primarily intended for commercial venue employees.
                This is NOT compatible with Sim Churn.
                """, tunable=SituationJobShifts.TunableFactory(), tuning_group=GroupNames.DEPRECATED), 'goal_scoring': Tunable(description="""
                The score for completing a goal
                """, tunable_type=int, default=1, tuning_group=GroupNames.SCORING), 'interaction_scoring': TunableList(description="""
                Test for interactions run. Each test can have a separate score.
                """, tunable=TunableTuple(description="""
                    Each affordance that satisfies the test will receive the
                    same score.
                    """, score=Tunable(description="""
                        Score for passing the test.
                        """, tunable_type=int, default=1), affordance_list=event_testing.tests_with_data.TunableParticipantRanInteractionTest(locked_args={'participant': ParticipantType.Actor, 'tooltip': None, 'running_time': None}), role_tags=OptionalTunable(description="""
                        If enabled then we will require that the target of the
                        interaction being scored is a sim and that sim
                        meets the criteria of the black and whitelists.
                        """, tunable=TunableTuple(whitelist=OptionalTunable(description="""
                                If enabled then we will make sure that the
                                target sim has at least one of the tags
                                in the role tags.
                                """, tunable=TunableSet(description="""
                                    The set of role tags that we will check
                                    against the role tags of the sim.
                                    """, tunable=TunableEnumEntry(description="""
                                        A single role tag to check against.
                                        """, tunable_type=Tag, default=Tag.INVALID, pack_safe=True))), blacklist=TunableSet(description="""
                                A set of tags that we will not apply the score
                                if the target sim has one of them.
                                """, tunable=TunableEnumEntry(description="""
                                    A single role tag to check against.
                                    """, tunable_type=Tag, default=Tag.INVALID, pack_safe=True))))), tuning_group=GroupNames.SCORING), 'crafted_object_scoring': TunableList(description="""
                Test for objects crafted. Each test can have a separate score.
                """, tunable=TunableTuple(description="""
                    Test for objects crafted. Each test can have a separate
                    score.
                    """, score=Tunable(description="""
                        Score for passing the test.
                        """, tunable_type=int, default=1), object_list=objects.object_tests.CraftedItemTest.TunableFactory(description="""
                        A test to see if the crafted item should give score.
                        """, locked_args={'tooltip': None})), tuning_group=GroupNames.SCORING), 'rewards': TunableMapping(description="""
                Rewards given to the sim in this job when situation reaches specific medals.
                """, key_type=TunableEnumEntry(SituationMedal, SituationMedal.TIN, description="""
                    Medal to achieve to get the corresponding benefits.
                    """), value_type=SituationJobReward.TunableFactory(description="""
                    Reward and LootAction benefits for accomplishing the medal.
                    """), key_name='medal', value_name='benefit', tuning_group=GroupNames.SCORING), 'give_rewards_to_npc': Tunable(description="""
                If true we will give this reward to NPCs instead of only to
                selectable sims.
                """, tunable_type=bool, default=False, tuning_group=GroupNames.SCORING), 'filter': TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=TunableSimFilter, tuning_group=GroupNames.SIM_FILTER), 'location_based_filter_terms': TunableList(description="""
                A set of filter terms, based on the current location, that
                augment the tuned filter. This allows for location-based
                variations.
                """, tunable=TunableLocationBasedFilterTermsSnippet(pack_safe=True), tuning_group=GroupNames.SIM_FILTER), 'zone_modifier_based_filter_terms': TunableList(description="""
                A set of filter terms, based on the active Zone Modifiers, that
                augment the tuned filter. This allows for zone-modifier-based
                variations.
                """, tunable=TunableZoneModifierBasedFilterTermsSnippet(pack_safe=True), tuning_group=GroupNames.SIM_FILTER), 'tags': TunableSet(description="""
                Designer tagging for making the game more fun.
                """, tunable=TunableEnumEntry(tunable_type=Tag, default=Tag.INVALID)), 'job_uniform': OptionalTunable(description="""
                If enabled, when a Sim is assigned this situation job, that Sim
                will switch into their outfit based on the Outfit Category.
                
                If the Outfit Category is SITUATION, then an outfit will be
                generated based on the passed in tags and the Sim will switch
                into that outfit.
                """, tunable=TunableTuple(description="""
                    """, outfit_change_reason=TunableEnumEntry(description="""
                        An enum that represents a reason for outfit change for
                        the outfit system.
                        
                        An outfit change reason is really a series of tests
                        that are run to determine which outfit category that
                        we want to switch into.
                        
                        In order to do this, add a new OutfitChangeReason entry
                        in outfit-enums module.
                        
                        Then go into
                        ClothingChangeTunables->Clothing Reasons To Outfits
                        and add a new entry to the map.
                        
                        Set this entry to your new enum entry.
                        
                        Then you can add new elements to the list of tests and
                        outfit categories that you want it to change the sim
                        into.
                        """, tunable_type=OutfitChangeReason, default=OutfitChangeReason.Invalid), outfit_change_priority=TunableEnumEntry(description="""
                        The outfit change priority.  Higher priority outfit
                        changes will override lower priority outfit changes.
                        """, tunable_type=DefaultOutfitPriority, default=DefaultOutfitPriority.NoPriority), playable_sims_change_outfits=Tunable(description="""
                        If checked, Playable Sims will change outfit when the job is set for the Sim. This
                        should be checked on things like user facing events,
                        but not Venue Background Event Jobs.
                        """, tunable_type=bool, default=True), zone_custom_outfit=Tunable(description="""
                        If checked, we would request the current zone to give a
                        special outfit for this job.
                        """, tunable_type=bool, default=False), use_sold_fashion_outfit=Tunable(description="""
                        If checked, we would request a fashion outfit 
                        that was recently sold as a situation outfit for this job.
                        """, tunable_type=bool, default=False), situation_outfit_generators=OptionalTunable(description="""
                        PLEASE READ CAREFULLY.
                        
                        If enabled, the situation will use the outfit tags
                        specified to generate an outfit for the sim's
                        SITUATION outfit category.
                        
                        Make sure to set outfit change reason to something that
                        will put the sim into the SITUATION outfit category or
                        you will not have the results that you expect!
                        """, tunable=TunableList(description="""
                            Only one of these items is picked randomly to 
                            select the outfit tags within this list.
                            E.g. If you want to host a costume party where the 
                            guests show up in either octopus costume or a shark 
                            costume, we would have two sets of tuning that can 
                            specify exclusive tags for the specific costumes. 
                            Thus we avoid accidentally generating a sharktopus 
                            costume.
                            
                            If you want your guests to always show up in 
                            sharktopus costumes then tune only one set of tags 
                            that enlist all the outfit tags that are associated 
                            with either shark or octopus.
                            
                            If some tags are only compatible with adults, and 
                            no outfit with that tag exists for children you
                            should add an outfit test for that set of tags
                            so that only adults can pick out of that item
                            on the list.
                            """, tunable=TunableTuple(description="""
                                Set of outfit generator and tests that will 
                                be run on the sim to validate if the generator 
                                is valid for this outfit.
                                """, generator=TunableOutfitGeneratorReference(pack_safe=True), tests=event_testing.tests.TunableTestSet(description="""
                                    Test set the sim will need to pass to be 
                                    able to wear the outfit correspnding to the 
                                    tuned tags.
                                    """), copy_category_override=OptionalTunable(description="""
                                    When set, this will make a copy of an outfit in 
                                    the specified outfit category.
                                    
                                    If we simply want to change the outfit category,
                                    rather than generating a new SITUATION outfit, please
                                    use Outfit Change Reason instead!
                                    
                                    This should only be used if we have multiple outcomes
                                    and want to persist the last chosen outfit.
                                    """, tunable=TunableEnumEntry(tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY)))))), disabled_name='no_uniform', enabled_name='uniform_specified'), 'apply_weather_based_uniform': Tunable(description="""
                If set (default), will apply weather based uniform.
                Only applied if no job_uniform tuned.
                """, tunable_type=bool, default=True), 'can_be_hired': Tunable(description="""
                This job can be hired.
                """, tunable_type=bool, default=True), 'allow_on_home_lot': Tunable(description="""
                Allow sims that live on current lot to be used for walkby, hired, ar autofill jobs.
                """, tunable_type=bool, default=False), 'is_guest': Tunable(description="""
                This job is a guest.
                Guests jobs are special in that it shows the hire control arrows so that
                it is easy for players to invite a number of random guests. We need this distinction on the UI
                side to override the tooltips on the hire control for something more appropriate
                for guests.
                """, tunable_type=bool, default=False), 'hire_cost': Tunable(description="""
                The cost to hire a Sim for this job in Simoleons.
                """, tunable_type=int, default=0), 'help_tooltip': OptionalTunable(description="""
            If enabled, this Job will have a Help Icon in the Situation Creation UI that will display this tooltip on
            hover.
            """, tunable=TunableLocalizedString(description="""
                The tooltip to show when the player hovers over the Help Icon for this Job.
                """), tuning_group=GroupNames.UI), 'game_breaker': Tunable(description="""
                If True then this job must be filled by a sim
                or the game will be broken. This is for the grim reaper and
                the social worker.
                """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES, tuning_filter=FilterTag.EXPERT_MODE), 'elevated_importance': Tunable(description="""
                If True, then filling this job with a Sim will be done before
                filling similar jobs in this situation. This will matter when
                starting a situation on another lot, when inviting a large number
                of Sims, visiting commercial venues, or when at the cap on NPCs.
                
                Examples:
                Wedding Situation: the Bethrothed Sims should be spawned before any guests.
                Birthday Party: the Sims whose birthday it is should be spawned first.
                Bar Venue: the Bartender should be spawned before the barflies.
                
                """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES, tuning_filter=FilterTag.EXPERT_MODE), 'no_show_action': TunableEnumEntry(situations.situation_types.JobHolderNoShowAction, default=situations.situation_types.JobHolderNoShowAction.DO_NOTHING, description="""
                                The action to take if no sim shows up to fill this job.
                                
                                Examples: 
                                If your usual maid doesn't show up, you want another one (REPLACE_THEM).
                                If one of your party guests doesn't show up, you don't care (DO_NOTHING)
                                If the President of the United States doesn't show up for the inauguration, you are hosed (END_SITUATION)
                                """, tuning_group=GroupNames.SPECIAL_CASES), 'died_or_left_action': TunableEnumEntry(situations.situation_types.JobHolderDiedOrLeftAction, default=situations.situation_types.JobHolderDiedOrLeftAction.DO_NOTHING, description="""
                                    The action to take if a sim in this job dies or leaves the lot.
                                    
                                    Examples: 
                                    If the bartender leaves the ambient bar situation, you need a new one (REPLACE_THEM)
                                    If your creepy uncle leaves the wedding, you don't care (DO_NOTHING)
                                    If your maid dies cleaning the iron maiden, you are out of luck for today (END_SITUATION).
                                    
                                    NB: Do not use REPLACE_THEM if you are using Sim Churn for this job.
                                    """, tuning_group=GroupNames.SPECIAL_CASES), 'sim_spawner_tags': TunableList(description="""
            A list of tags that represent where to spawn Sims for this Job when they come onto the lot.
            NOTE: Sims spawn either randomly or in order of valid tags see 'Use Random Sim Spawner Tag'
            """, tunable=TunableEnumEntry(tunable_type=Tag, default=Tag.INVALID)), 'use_random_sim_spawner_tag': Tunable(description="""
            If checked, the spawned sim will randomly select a spawn location out of all valid spawn locations.
            If unchecked, the sim will pick the first valid sim spawner tag in the order of tuning.
            ie if Tag[0] has valid location use one of those otherwise -> Tag[1] -> etc
            """, tunable_type=bool, default=True), 'spawn_at_lot': Tunable(description="""
            If checked we will spawn this sim at spawn points that are linked
            to this lot.  Otherwise we will ignore that and spawn them at any
            lot's tags.
            """, tunable_type=bool, default=True), 'sim_spawn_action': TunableSpawnActionVariant(description="""
            Define the methods to show the Sim after spawning on the lot.
            """), 'sim_spawner_leave_option': TunableEnumEntry(description="""
            This, in conjunction with Sim Spawner Leave Saved Tags, controls
            which spawn point the Sim chosen for this job will leave to.

            SPAWN_ANY_POINT_WITH_CONSTRAINT_TAGS: Randomly choose a spawn point
            with a tag tuned on the leave interaction's Spawn Point Constraint.

            SPAWN_SAME_POINT: Use the same spawn point the the Sim spawned in
            from.
            
            SPAWN_ANY_POINT_WITH_SAVED_TAGS: Randomly choose a spawn point with
            the saved tags.
            
            SPAWN_DIFFERENT_POINT_WITH_SAVED_TAGS: Choose the spawn point with
            the saved tags that is furthest from the spawn point the Sim
            spawned in from.
            """, tunable_type=SpawnPointOption, default=SpawnPointOption.SPAWN_SAME_POINT), 'sim_spawner_leave_saved_tags': OptionalTunable(description="""
            This, in conjunction with Sim Spawner Leave Option, controls which
            spawn point the Sim chosen for this job will leave to. The default
            behavior is to use the same tags as Sim Spawner Tags.
            """, tunable=TunableList(description="""
                The saved tags to store on the Sim to help the Sim decide
				which spawn point to leave to.
                """, tunable=TunableEnumWithFilter(tunable_type=Tag, default=Tag.INVALID, filter_prefixes=SPAWN_PREFIX)), disabled_name='use_sim_spawner_tags', enabled_name='use_custom_spawner_tags'), 'emotional_setup': TunableList(description="""
                Apply the WeightedSingleSimLootActions on the sim that is assigned this job. These are applied
                only on NPC sims since the tuning is forcing changes to emotions.
                
                E.g. an angry mob at the bar, flirty guests at a wedding party.
                """, tunable=TunableTuple(single_sim_loot_actions=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('WeightedSingleSimLootActions',)), weight=Tunable(int, 1, description='Accompanying weight of the loot.')), tuning_group=GroupNames.ON_CREATION), 'commodities': TunableList(description="""
                Update the commodities on the sim that is assigned this job. These are applied only on
                NPC sims since the tuning is forcing changes to statistics that have player facing effects.
             
                E.g. The students arrive at the lecture hall with the bored and sleepy commodities.
                """, tunable=TunableStatisticChange(locked_args={'subject': ParticipantType.Actor, 'advertise': False, 'chance': SuccessChance.ONE, 'tests': None}), tuning_group=GroupNames.ON_CREATION), 'ignore_on_creation_restrictions': Tunable(description="""
            The On Creation tunables (Emotional Setup and Commodities) will only
            be applied if the Sim is in no other Situations and is actively being
            created for this Situation/Job. In some cases, like Diners at Restaurants, 
            we want to ignore these restrictions so Commodity and Emotional changes are 
            made when this Situation Job is applied.
            
            NOTE: On Creation tunables are still only applied to NPC Sims. This
            restriction can not be ignored. Also, please consult your GPE partner
            before you tick this box. It can lead to some very bad bugs if multiple
            situations are trying to mess with a Sim's emotions/commodities.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.ON_CREATION), 'requirement_text': TunableLocalizedString(description="""
                A string that will be displayed in the sim picker for this
                job in the situation window.
                """, allow_none=True), 'goodbye_notification': TunableVariant(description="""
                The \"goodbye\" notification that will be set on Sims with this
                situation job. This notification will be displayed when the
                Sim leaves the lot (unless it gets overridden later).
                Examples: the visitor job sets the \"goodbye\" notification to
                something so the player knows when visitors leave; the party
                guest roles use \"No Notification\", because we don't want 20-odd
                notifications when a party ends; the leave lot jobs use \"Use
                Previous Notification\" because we want leaving Sims to display
                whatever notification was set earlier.
                """, notification=TunableUiDialogNotificationSnippet(), locked_args={'no_notification': None, 'never_use_notification_no_matter_what': SetGoodbyeNotificationElement.NEVER_USE_NOTIFICATION_NO_MATTER_WHAT, 'use_previous_notification': DEFAULT}, default='no_notification'), 'additional_filter_for_user_selection': TunableReference(description="""
                An additional filter that will run for the situation job if
                there should be specific additional requirements for selecting
                specific sims for the role rather than hiring them.
                
                Will be or'd with any filters in additional filter list for user selection
                
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), allow_none=True, needs_tuning=True), 'cell_enabled_tests': OptionalTunable(description="""
            Test to see if the cell from a Situation Sim Picker being opened from Role Slotter in Situation Creation
            UI should be enabled or not.
            If it does not pass, it will disable the cell and optionally override the tooltip. If it fails on a test
            with no tooltip tuned, the Relationship tooltip may show. 
            This will only apply to Sims who pass the Sim Filter.
            The actor is the Sim getting the job and the target the requesting Sim; tokens for the tooltip will
            match that (ex: {0.SimFirstName} as actor, {1.SimFirstName} as target).
            """, tunable=TunableTestSetWithTooltip(), tuning_group=GroupNames.PICKERTUNING), 'additional_filter_list_for_user_selection': TunableList(description="""
                List of additional filters that will run for the situation job if
                there should be specific additional requirements for selecting
                specific sims for the role rather than hiring them.
                Sims only need to pass one of the filters.
                
                Will be or'd with any filter in additional filter for user selection
                """, tunable=TunableReference(description="""
                    An additional filter that will run for the situation job if
                    there should be specific additional requirements for selecting
                    specific sims for the role rather than hiring them.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER))), 'recommended_objects': TunableList(description="""
                A list of objects that are recommended to be on a lot to get
                the most out of this job
                """, tunable=TunableVenueObject(description="""
                        Specify object tag(s) that should be on this lot.
                        Allows you to group objects, i.e. weight bench,
                        treadmill, and basketball goals are tagged as
                        'exercise objects.'
                        """), export_modes=ExportModes.All), 'confirm_leave_situation_for_work': Tunable(description="""
            Sims in situations who go to work will automatically be pulled out
            of the situation. If this is enabled, a dialog will show for
            playable Sims, asking player to confirm going to work, decline
            going, or take PTO (if Sim has any).
            
            Dialog that shows up is tunable at:
            careers.career_tuning -> Career -> Leave_Event_Confirmation
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'participating_npcs_should_ignore_work': Tunable(description="""
            If checked, any NPC Sims running this situation job will continue
            to do so instead of leaving for work when the time comes.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'should_revalidate_sim_on_load': Tunable(description="""
            If true we will revalidate the sim infos in the situation on
            load.  This means that if something happened to cause the sims to
            become invalidated then they will be counted as a no show on load.
            This is mostly to protect if someone messes with the sim in manage
            households to a point where they can no longer recover the
            situation.  Set this to false if the sitaution should continue with
            them under all circumstances.
            Ex: During the birthday party that sim who ages up may become
            invalid to age after they end up aging up.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SPECIAL_CASES), 'blacklist_info': TunableList(description="""
            Allows a sim to be blacklisted from being available for future jobs
            for the specified duration and job type(s).
            """, tunable=TunableTuple(blacklist_time=Tunable(description="""
                    When a Sim is removed from a situation, they are added to the
                    blacklist for this time duration in hours.
                    """, tunable_type=int, default=8), blacklist_tag=TunableEnumEntry(description="""
                    When a Sim is removed from a situation, they are added to the
                    blacklist with this tag. This allows a sim to be blacklisted
                    for some job types, but not others.
                    """, tunable_type=Tag, default=Tag.INVALID))), 'do_not_spawn': Tunable(description="""
            If enabled, this sim won't actually be invited to fill the job.
            This is used for Funerals or other situations where details of a
            sim are needed, but the sim itself isn't.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'hide_from_creation_ui': Tunable(description="""
            If enabled, this job will be hidden from view in the SituationCreation panel.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'sim_auto_invite_chance': TunablePercent(description="""
            The chance that this job will get auto-filled. Used for Funerals to
            only occasionally add 'uninvited guests' to the situation.
            """, default=100, tuning_group=GroupNames.SIM_AUTO_INVITE), 'border_image': TunableResourceKey(description="""
            Border to be displayed for the job of the sim.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, tuning_group=GroupNames.UI), 'include_assigned_jobs_as_requesting_sims': TunableList(description="""
            If a sim has been assigned to one of these jobs, include them
            as one of the requesting sims for the Filter.
            """, tunable=TunableReference(description="""
                The Situation Job to consider.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB)), tuning_group=GroupNames.SIM_FILTER), 'custom_filters': TunableList(description="""
            A list of custom filters that can be used to filter Sims in the picker.
            """, tunable=TunableCustomSimFilter(), tuning_group=GroupNames.PICKERTUNING)}

    def __init__(self, init_blueprint_func=None):
        if init_blueprint_func is not None:
            init_blueprint_func(self)

    @staticmethod
    def get_spawn_action(job):
        if SituationJob._job_to_weighted_spawn_action_list is not None and job in SituationJob._job_to_weighted_spawn_action_list:
            if random.random() < SituationJob.ALTERNATIVE_SPAWN_BEHAVIOR.chance_of_using_instance_spawn_action:
                return job.sim_spawn_action
            weighted_action_list = SituationJob._job_to_weighted_spawn_action_list[job]
            return weighted_random_item(weighted_action_list)
        return job.sim_spawn_action

    @blueprintmethod
    def _verify_tuning_callback(self):
        messages = []
        if self.died_or_left_action == situations.situation_types.JobHolderDiedOrLeftAction.REPLACE_THEM:
            messages.append('Died Or Left Action == REPLACE_THEM')
        if self.churn is not None:
            messages.append('Sim Churn')
        if self.sim_shifts is not None:
            messages.append('Sim Shifts')
        if len(messages) > 1:
            message = ', and '.join(messages)
            logger.error('Situation job :{} must use only one of {}', self, message)
        tuned_tags = list()
        for bi in self.blacklist_info:
            if bi.blacklist_time is 0:
                logger.error('Situation job :{} has a tuned blacklist time of 0.', self)
            if bi.blacklist_tag == Tag.INVALID:
                logger.error('Situation job :{} has an untuned blacklist tag. INVALID is not a valid choice.', self)
            tuned_tags.append(bi.blacklist_tag)
        if tuned_tags and len(tuned_tags) != len(set(tuned_tags)):
            logger.error('Situation job :{} has blacklist data with duplicate tags.', self)

    @blueprintmethod
    def get_score(self, event, resolver, **kwargs):
        if event == event_testing.test_variants.TestEvent.InteractionComplete:
            target = resolver.get_participant(ParticipantType.TargetSim)
            if target is not None:
                target = target.get_sim_instance()
            for score_list in self.interaction_scoring:
                if score_list.role_tags is not None:
                    if target is None:
                        continue
                    should_apply_score = False
                    for situation in services.get_zone_situation_manager().get_situations_sim_is_in(target):
                        role_tags = situation.get_role_tags_for_sim(target)
                        if score_list.role_tags.blacklist & role_tags:
                            should_apply_score = False
                            break
                        if score_list.role_tags.whitelist is None:
                            should_apply_score = True
                        elif score_list.role_tags.whitelist & situation.get_role_tags_for_sim(target):
                            should_apply_score = True
                            if not score_list.role_tags.blacklist:
                                break
                    if not should_apply_score:
                        pass
                    elif resolver(score_list.affordance_list):
                        return score_list.score
                if resolver(score_list.affordance_list):
                    return score_list.score
        elif event == event_testing.test_variants.TestEvent.ItemCrafted:
            for score_list in self.crafted_object_scoring:
                if resolver(score_list.object_list):
                    return score_list.score
        return 0

    @blueprintmethod
    def get_auto_invite(self) -> 'int':
        if random.random() > self.sim_auto_invite_chance:
            return 0
        if self.churn is not None:
            interval = self.churn.get_auto_populate_interval()
        else:
            if self.sim_shifts is not None:
                return self.sim_shifts.get_shift_staffing()
            if self.sim_auto_invite.upper_bound > 0:
                interval = AutoPopulateInterval(min=self.sim_auto_invite.lower_bound, max=self.sim_auto_invite.upper_bound)
            else:
                return 0
        auto_invite = random.randrange(interval.min, interval.max + 1)
        return auto_invite

    @blueprintmethod
    def get_additional_filter_terms(self) -> 'List[BaseFilterTerm]':
        if self.filter is TunableSimFilter.BLANK_FILTER:
            return ()
        snippet_filters = (self.zone_modifier_based_filter_terms, self.location_based_filter_terms)
        additional_filter_terms = ()
        for snippet_filter in snippet_filters:
            for filter_terms in snippet_filter:
                additional_filter_terms += filter_terms.get_filter_terms()
        return additional_filter_terms

    @blueprintmethod
    def can_sim_be_given_job(self, sim_id, requesting_sim_info, gsi_source_fn=None):
        if self.filter is None:
            return True

        def get_sim_filter_gsi_name():
            return 'Request to check if {} matches filter from {}'.format(sim_id, self)

        return services.sim_filter_service().does_sim_match_filter(sim_id, sim_filter=self.filter, requesting_sim_info=requesting_sim_info, additional_filter_terms=self.get_additional_filter_terms(), gsi_source_fn=gsi_source_fn or get_sim_filter_gsi_name)

    @blueprintmethod
    def get_common_blacklist_categories(self) -> 'SituationCommonBlacklistCategory':
        common_blacklist_categories = SituationCommonBlacklistCategory.ACTIVE_HOUSEHOLD
        if not self.allow_on_home_lot:
            common_blacklist_categories = common_blacklist_categories | SituationCommonBlacklistCategory.ACTIVE_LOT_HOUSEHOLD
        return common_blacklist_categories

