# Decompiled with unpyc3
from drama_scheduler.drama_node_types import DramaNodeType
from event_testing.resolver import SingleObjectResolver
from interactions import ParticipantType, ParticipantTypeSingleSim
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableList, OptionalTunable, TunableFactory, Tunable, TunableRange, TunableReference, TunableMapping, TunableEnumEntry
from sims4.tuning.tunable_base import GroupNames
from ui.ui_dialog_notification import UiDialogNotification, TunableUiDialogNotificationSnippet
import services
import sims4
import singletons
logger = sims4.log.Logger('DramaNode', default_owner='msundaram')

class FestivalContestSubmitElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'success_notification_by_rank': TunableList(description="""
            Notifications displayed if submitted object is large enough to be ranked in
            the contest. Index refers to the place that the player is in currently.
            1st, 2nd, 3rd, etc.
            """, tunable=UiDialogNotification.TunableFactory(), tuning_group=GroupNames.UI), 'unranked_notification': OptionalTunable(description="""
            If enabled, notification displayed if submitted object is not large enough to rank in
            the contest. 
            """, tunable=TunableUiDialogNotificationSnippet(description="""
                The notification that will appear when the submitted object does not rank.
                """), tuning_group=GroupNames.UI), 'festival_submit_affordance_drama_node_map': TunableMapping(description="""
            map of festival submit picker affordances to festival contest drama node and sub nodes
            """, key_type=TunableReference(description="""
                Reference to the picker affordance running the associated 
                drama node based on picked object.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), allow_none=False), value_type=TunableReference(description="""
                A drama node or sub node that we will check against the running 
                festivals for the picker affordance
                """, manager=services.get_instance_manager(sims4.resources.Types.DRAMA_NODE), class_restrictions=('FestivalContestDramaNode', 'FestivalContestSubDramaNode')), tuning_group=GroupNames.GENERAL), 'participant_to_submit': TunableEnumEntry(description="""
            The participant to be used when submitting an object to a competition. This is by default PickedObject as that
            is what most of the contests expect to use.
            """, tunable_type=ParticipantType, default=ParticipantType.PickedObject)}

    def _do_behavior(self):
        resolver = self.interaction.get_resolver()
        obj = self.interaction.get_participant(self.participant_to_submit)
        picker_affordances = self.interaction.continuation_affordance_chain
        festival_submit_affordance_drama_node_map = self.festival_submit_affordance_drama_node_map
        if obj is None:
            logger.error('{} does not have {} participant', resolver, self.participant_to_submit)
            return False
        sim = self.interaction.sim
        if sim is None:
            logger.error('{} does not have sim participant', resolver)
            return False
        drama_node_for_affordance = None
        if picker_affordances:
            for picker_affordance in picker_affordances:
                if picker_affordance in festival_submit_affordance_drama_node_map:
                    drama_node_for_affordance = festival_submit_affordance_drama_node_map[picker_affordance]
                    break
        running_contests = services.drama_scheduler_service().get_running_nodes_by_drama_node_type(DramaNodeType.FESTIVAL)
        for contest in running_contests:
            if drama_node_for_affordance is not None and drama_node_for_affordance is not type(contest):
                continue
            if hasattr(contest, 'festival_contest_tuning'):
                if contest.festival_contest_tuning is None:
                    continue
                if contest.is_during_pre_festival():
                    continue
                if self._enter_object_into_contest(contest, sim, obj, resolver):
                    return True
        logger.error('{} no valid active Contest', resolver)
        return False

    def _enter_object_into_contest(self, contest, sim, obj, resolver):
        object_test_resolver = SingleObjectResolver(obj)
        if not contest.festival_contest_tuning._object_tests.run_tests(object_test_resolver):
            return False
        score = contest.festival_contest_tuning._score_method.calculate_score_for_contest(obj_entry=obj, resolver=resolver)
        if score is None:
            return False
        if contest.festival_contest_tuning._destroy_object_on_submit and not self._destroy_object(contest, sim, obj, resolver):
            return False
        self._add_score(contest, sim, obj, resolver, score)
        contest.festival_contest_tuning._score_method.post_submit(obj)
        return True

    def _destroy_object(self, contest, sim, obj, resolver):
        obj.make_transient()
        return True

    def _add_score(self, contest, sim, obj, resolver, score) -> None:
        rank = contest.add_score(sim, obj, score)
        if rank is not None:
            if rank >= len(self.success_notification_by_rank):
                return
            notification = self.success_notification_by_rank[rank]
            dialog = notification(sim, target_sim_id=sim.id, resolver=resolver)
            dialog.show_dialog()
        elif self.unranked_notification is not None:
            dialog = self.unranked_notification(sim, target_sim_id=sim.id, resolver=resolver)
            dialog.show_dialog()

class FestivalContestAwardWinners(BaseLootOperation):
    FACTORY_TUNABLES = {'skip_if_no_entry': Tunable(description="""
            Skip showing the results if the player did not enter the contest.
            """, tunable_type=bool, default=False)}

    def __init__(self, *args, skip_if_no_entry=False, **kwargs):
        super().__init__(*args, **kwargs)
        self._skip_if_no_entry = skip_if_no_entry

    def _apply_to_subject_and_target(self, subject, target, resolver) -> None:
        running_contests = services.drama_scheduler_service().get_running_nodes_by_drama_node_type(DramaNodeType.FESTIVAL)
        for contest in running_contests:
            if hasattr(contest, 'festival_contest_tuning'):
                if contest.festival_contest_tuning is None:
                    continue
                if contest.is_during_pre_festival():
                    continue
                show_fallback_dialog = contest.has_user_submitted_entry() if self._skip_if_no_entry else True
                contest.award_winners(show_loser_notifications=show_fallback_dialog)
                return
        logger.error('No festival contest is currently running, cannot award winners')

    @TunableFactory.factory_option
    def subject_participant_type_options(description=singletons.DEFAULT, **kwargs):
        return BaseLootOperation.get_participant_tunable(*('subject',), participant_type_enum=ParticipantTypeSingleSim, **kwargs)

class FestivalContestAddScoreMultiplier(BaseLootOperation):
    FACTORY_TUNABLES = {'multiplier': TunableRange(description="""
            The amount that the Sim's score within a contest will be multiplied.
            """, tunable_type=float, default=1.0, minimum=0), 'contest': TunableReference(description="""
            A reference to the contest to add the multiplier to.
            """, manager=services.get_instance_manager(sims4.resources.Types.DRAMA_NODE), pack_safe=True, class_restrictions=('FestivalContestDramaNode', 'MajorOrganizationEventDramaNode', 'FestivalContestSubDramaNode'))}

    @TunableFactory.factory_option
    def subject_participant_type_options(description=singletons.DEFAULT, **kwargs):
        return BaseLootOperation.get_participant_tunable(*('subject',), participant_type_enum=ParticipantTypeSingleSim, **kwargs)

    def __init__(self, *args, multiplier=1.0, contest=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._multiplier = multiplier
        self._contest = contest

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if self._contest is None:
            return
        running_contests = services.drama_scheduler_service().get_running_nodes_by_class(self._contest)
        for contest in running_contests:
            if contest.is_during_pre_festival():
                continue
            contest.add_sim_score_multiplier(subject.sim_id, self._multiplier)
            return
        logger.error('No festival contest of type {} is currently running.  Cannot apply multiplier.')

