# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from sims.sim_info import SimInfo
    from typing import *
from event_testing.resolver import DoubleSimResolver, SingleSimResolver
from sims.sim_dialogs import SimPersonalityAssignmentDialog
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, Tunable, TunableTuple, TunableReference, TunableList, TunableSet, OptionalTunable, TunableVariant, TunablePercent, TunableMapping, TunableRange
from sims4.tuning.tunable_base import GroupNames
from sims4 import random
from sims.aging.aging_enums import AgeSpeeds
from snippets import define_snippet
from ui.ui_dialog import PhoneRingType
from ui.ui_dialog_notification import UiDialogNotification
import services
import random
import sims4.resources

class AgingTransition(HasTunableSingletonFactory, AutoFactoryInit):

    class _AgeTransitionShowDialog(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'dialog': SimPersonalityAssignmentDialog.TunableFactory(locked_args={'phone_ring_type': PhoneRingType.NO_RING}), 'post_age_up_dialog_loots': TunableList(description="""
                Loots to run after the age up dialog has been closed on the Sim aging up.
                """, tunable=TunableReference(description="""
                    A list of loots to apply to the Sim that is aging up after the age up dialog.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))}

        def __call__(self, sim_info, **kwargs):
            resolver = SingleSimResolver(sim_info)

            def on_response(dlg):
                if dlg.accepted:
                    sim_info.resend_trait_ids()
                    if self.post_age_up_dialog_loots:
                        for loot in self.post_age_up_dialog_loots:
                            loot.apply_to_resolver(resolver)

            dialog = self.dialog(sim_info, assignment_sim_info=sim_info, resolver=resolver)
            dialog.show_dialog(on_response=on_response, **kwargs)

    class _AgeTransitionShowNotification(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'dialog': UiDialogNotification.TunableFactory()}

        def __call__(self, sim_info, **__):
            dialog = self.dialog(sim_info, resolver=SingleSimResolver(sim_info))
            dialog.show_dialog()

    FACTORY_TUNABLES = {'age_up_warning_notification': OptionalTunable(tunable=UiDialogNotification.TunableFactory(description="""
                Notification to show up when Age Up is impending.
                """, tuning_group=GroupNames.UI)), 'age_up_available_notification': OptionalTunable(tunable=UiDialogNotification.TunableFactory(description="""
                Notification to show when Age Up is ready.
                """, tuning_group=GroupNames.UI)), '_legacy_age_duration': Tunable(description="""
            The legacy time, in Sim days, required for a Sim to be eligible to
            transition from this age to the next one. Use maximum of legacy age
            duration for this value.
            """, tunable_type=float, default=1), '_age_durations': TunableTuple(description="""
            The time, in Sim days, required for a Sim to be eligible to
            transition from this age to the next one. 
            """, age_fast=Tunable(tunable_type=float, default=1), age_normal=Tunable(tunable_type=float, default=2), age_slow=Tunable(tunable_type=float, default=3)), 'trait_age_duration_mutliplier': TunableMapping(description="""
            A mapping of trait to age duration multiplier that increases (or technically decreases
            if the value is less than 1.0) the age duration for this transition.
            """, key_name='trait', key_type=TunableReference(description="""
                The trait a Sim must have in order to get the mutlipler for the age duration of this
                aging transition.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), value_name='age_duration_multiplier', value_type=TunableRange(description="""
                The multiplier to apply if the associated trait is equipped on the Sim. Any value
                above 1.0 will increase and values below 1.0 will decrease the age duration.
                """, tunable_type=float, minimum=0, default=1.0)), '_use_initial_age_randomization': Tunable(description="""
            If checked, instead of randomizing the duration of each individual age,
            the sims's initial age progress will be randomly offset on first load. 
            """, tunable_type=bool, default=True), '_initial_age_randomization_limit': TunablePercent(description="""
            Sets the upper limit, as a percentage value, of how much of an age stage can
            be randomized within. If set to 50%, anywhere from 0% to 50% of the age stage
            can be set as completed upon first load.
            """, default=50), 'age_transition_warning': Tunable(description="""
            Number of Sim days prior to the transition a Sim will get a warning
            of impending new age.
            """, tunable_type=float, default=1), 'age_transition_delay': Tunable(description="""
            Number of Sim days after transition time elapsed before auto- aging
            occurs.
            """, tunable_type=float, default=1), 'age_transition_dialog': TunableVariant(description="""
            The dialog or notification that is displayed when the Sim ages up.
            """, show_dialog=_AgeTransitionShowDialog.TunableFactory(), show_notification=_AgeTransitionShowNotification.TunableFactory(), locked_args={'no_dialog': None}, default='no_dialog', tuning_group=GroupNames.UI), 'age_trait': TunableReference(description="""
            The age trait that corresponds to this Sim's age
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)), 'age_up_reward_traits': TunableList(description="""
            A list of reward traits that can be given to a sim when they age up
            via this transition. This is used to detect the trait on the sim
            so it can be shown in this dialog.
            
            It is possible the sim doesn't have any of these traits, in that case
            nothing is shown.
            """, tunable=TunableReference(description="""
                A reward trait that can be given to a sim when they age up.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True)), 'age_up_reward_trait_text': TunableLocalizedStringFactory(description="""
            Text to show for reward trait, if applicable.
            """, allow_none=True), 'relbit_based_loot': TunableList(description="""
            List of loots given based on bits set in existing relationships.
            Applied after per household member loot.
            """, tunable=TunableTuple(description="""
                Loot given to sim aging up (actor) and each sim (target) with a
                \"chained\" relationship via recursing through the list of relbit
                sets.
                """, relationship=TunableList(description="""
                    List specifying a series of relationship(s) to recursively 
                    traverse to find the desired target sim.  i.e. to find 
                    \"cousins\", we get all the \"parents\".  And then we 
                    get \"aunts/uncles\" by getting the \"siblings\" of those 
                    \"parents\".  And then we finally get the \"cousins\" by 
                    getting the \"children\" of those \"aunts/uncles\".
                    
                    So:
                     Set of \"parent\" bitflag(s)
                     Set of \"sibling\" bitflag(s)
                     Set of \"children\" bitflag(s)
                    
                    Can also find direct existing relationships by only having a
                    single entry in the list.
                    """, tunable=TunableSet(description="""
                        Set of relbits to use for this relationship.
                        """, tunable=TunableReference(description="""
                            The relationship bit between greeted Sims.
                            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',), pack_safe=True))), loot=TunableList(description="""
                    Loot given between sim aging up and sims with the previously
                    specified chain of relbits. (may create a relationship).
                    """, tunable=TunableReference(description="""
                        A loot action given to sim aging up.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))), tuning_group=GroupNames.TRIGGERS), 'per_household_member_loot': TunableList(description="""
            Loots given between sim aging up (actor) and each sim in that sims
            household (target).  Applied before relbit based loot'
            """, tunable=TunableReference(description="""
                A loot action given between sim aging up (actor) and each sim in
                that sims household (target).
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), tuning_group=GroupNames.TRIGGERS), 'single_sim_loot': TunableList(description="""
            Loots given to sim aging up (actor). Last loot applied.
            """, tunable=TunableReference(description="""
                A loot action given to sim aging up.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), tuning_group=GroupNames.TRIGGERS)}

    def get_age_duration(self, sim_info):
        return self._age_durations[sim_info._age_speed_setting]*self._get_age_duration_multiplier(sim_info)

    def get_age_duration_at_speed(self, sim_info:'SimInfo', age_speed:'AgeSpeeds') -> 'float':
        return self._age_durations[age_speed]*self._get_age_duration_multiplier(sim_info)

    def get_normal_age_duration(self, sim_info:'SimInfo') -> 'float':
        return self.get_age_duration_at_speed(sim_info, AgeSpeeds.NORMAL)

    def _get_age_duration_multiplier(self, sim_info):
        total_multiplier = 1.0
        for (trait, multiplier) in self.trait_age_duration_mutliplier.items():
            if sim_info.has_trait(trait):
                total_multiplier *= multiplier
        return total_multiplier

    def get_randomized_initial_progress(self, sim_info, age_progress):
        if self._use_initial_age_randomization:
            max_randomizable_age_duration = self.get_age_duration(sim_info)*self._initial_age_randomization_limit
            seed = (self.age_trait.guid64, sim_info.sim_id)
            rand = random.Random(seed)
            age_progress = rand.uniform(0, max_randomizable_age_duration)
        return age_progress

    def _apply_aging_transition_relbit_loot(self, source_info, cur_info, relbit_based_loot, level):
        if level == len(relbit_based_loot.relationship):
            resolver = DoubleSimResolver(source_info, cur_info)
            for loot in relbit_based_loot.loot:
                loot.apply_to_resolver(resolver)
            return
        relationship_tracker = cur_info.relationship_tracker
        for target_sim_id in relationship_tracker.target_sim_gen():
            if set(relationship_tracker.get_all_bits(target_sim_id)) & relbit_based_loot.relationship[level]:
                new_sim_info = services.sim_info_manager().get(target_sim_id)
                self._apply_aging_transition_relbit_loot(source_info, new_sim_info, relbit_based_loot, level + 1)

    def apply_aging_transition_loot(self, sim_info):
        if self.per_household_member_loot:
            for member_info in sim_info.household.sim_info_gen():
                if member_info is sim_info:
                    continue
                resolver = DoubleSimResolver(sim_info, member_info)
                for household_loot in self.per_household_member_loot:
                    household_loot.apply_to_resolver(resolver)
        for relbit_based_loot in self.relbit_based_loot:
            self._apply_aging_transition_relbit_loot(sim_info, sim_info, relbit_based_loot, 0)
        resolver = SingleSimResolver(sim_info)
        for loot in self.single_sim_loot:
            loot.apply_to_resolver(resolver)

    def show_age_transition_dialog(self, sim_info, **kwargs):
        if self.age_transition_dialog is not None:
            self.age_transition_dialog(sim_info, age_up_reward_traits=self.age_up_reward_traits, age_up_reward_trait_text=self.age_up_reward_trait_text, **kwargs)

(TunableAgingTransitionReference, _) = define_snippet('Aging_Transition', AgingTransition.TunableFactory())
