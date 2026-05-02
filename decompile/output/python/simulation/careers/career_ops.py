# Decompiled with unpyc3
import random
from careers.career_enums import CareerCategory, CareerPromotionReason
from protocolbuffers import Consts_pb2
from interactions import ParticipantType, ParticipantTypeSingle
from interactions.utils.loot_basic_op import BaseLootOperation
from objects import ALL_HIDDEN_REASONS
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableReference, TunableEnumEntry, TunableEnumFlags, TunableVariant, TunableTuple, TunableList, Tunable, TunableRange, TunableFactory, OptionalTunable, TunableSimMinute, TunableSet, TunableInterval
import enum
import services
import sims4.log
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
logger = sims4.log.Logger('Career')

class CareerOps(enum.Int):
    JOIN_CAREER = 0
    QUIT_CAREER = 1
    CALLED_IN_SICK = 2

class CareerLevelOps(enum.Int):
    PROMOTE = 0
    DEMOTE = 1

class CareerTimeOffReason(DynamicEnum):
    NO_TIME_OFF = 0
    PTO = 1
    FAKE_SICK = 2
    MISSING_WORK = 3
    WORK_FROM_HOME = 4
    WORK_FROM_HOME_NOBLE = 5

class CareerLevelOp(BaseLootOperation):
    FACTORY_TUNABLES = {'career': TunableReference(description="""
            The career upon which we'll be promoting/demoting the Sim.
            If the Sim doesn't have this career or there's a reason the career
            can't be promoted/demoted, nothing will happen.
            """, manager=services.get_instance_manager(sims4.resources.Types.CAREER)), 'operation': TunableEnumEntry(description="""
            The operation to perform on the career.
            """, tunable_type=CareerLevelOps, default=CareerLevelOps.PROMOTE), 'reason': OptionalTunable(description="""
            If specified, this will be used as the reason for the promotion
            """, tunable=TunableEnumEntry(description='The reason for the promotion', tunable_type=CareerPromotionReason, default=CareerPromotionReason.NONE))}

    def __init__(self, career, operation, reason, **kwargs):
        super().__init__(**kwargs)
        self._career = career
        self._operation = operation
        self._reason = reason

    def _apply_to_subject_and_target(self, subject, target, resolver):
        career = subject.careers.get(self._career.guid64)
        demote = self._operation == CareerLevelOps.DEMOTE
        if career is None or not career.can_change_level(demote=demote):
            return
        if demote:
            career.demote()
        else:
            career.promote(reason=self._reason)

class CareerLootOp(BaseLootOperation):
    CAREER_REFERENCE = 0
    CAREER_PARTICIPANT = 1
    CAREER_ALL = 2
    OP_PERFORMANCE = 0
    OP_MONEY = 1
    OP_RETIRE = 2
    OP_PTO = 3
    OP_TAKE_DAY_OFF = 4
    OP_PROMOTE = 5
    OP_DEMOTE = 6
    OP_FINE = 7
    OP_FIRE = 8
    OP_QUIT = 9
    OP_JOIN = 10
    OP_LAY_OFF = 11
    OP_CLEAR_ASSIGNMENTS = 12

    @TunableFactory.factory_option
    def career_options(*, pack_safe=False):
        return {'career': TunableVariant(description="""
                The career to apply loot to.
                """, career_reference=TunableTuple(description="""
                    Reference to the career.
                    """, reference=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER), pack_safe=pack_safe), locked_args={'id_type': CareerLootOp.CAREER_REFERENCE}), participant_type=TunableTuple(description="""
                    The id of the career upon which the op will be applied to. Sim
                    Participant must have the career. Typically should be PickedItemId
                    if this loot is being applied by the continuation of a
                    CareerPickerSuperInteraction.
                    """, participant=TunableEnumFlags(enum_type=ParticipantType, default=ParticipantType.PickedItemId), locked_args={'id_type': CareerLootOp.CAREER_PARTICIPANT}), all_careers=TunableTuple(description="""
                    Apply the operation to all of the Sim's careers.
                    """, career_filters=OptionalTunable(TunableTuple(description="""
                        Filters for careers
                        """, whitelist=TunableSet(description="""
                            This will check if any one of the given careers are present.
                            A career that is whitelisted overrides the career's existence in the blacklist_categories
                            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER), pack_safe=True)), blacklist=TunableSet(description="""
                            Should be called \"Ignore List\".  Set of careers that will be ignored
                            on the Sim.  If the Sim only had these careers, it would be like having no careers.
                            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER), pack_safe=True)), blacklist_categories=TunableSet(description="""
                            Specify what category of careers to blacklist
                            Even though career is in blacklist categories, if it is in whitelist, accept it
                            """, tunable=TunableEnumEntry(description="""
                                The career category to blacklist. 
                                """, tunable_type=CareerCategory, default=CareerCategory.Invalid)), user_level=OptionalTunable(TunableInterval(description="""
                            Threshold test for the current user value of a career. If user_level
                            is set without career then it will pass if any of their careers 
                            pass the threshold test. If set along with career then it will only
                            pass if the specified career passes the threshold test for user 
                            level. 
                            
                            The min and max for the user level are inclusive. So the Sim
                            can have any career level that meets the following equation and it
                            will pass.
                            
                            min <= current career level <= max.
                            """, tunable_type=int, default_lower=1, default_upper=11, minimum=0, maximum=11)), allow_invisible_careers=Tunable(description="""
                            If checked, this test will also allow non-visible careers (such as
                            Odd Jobs) to tested against.
                            """, tunable_type=bool, default=False), limit_careers=OptionalTunable(TunableRange(description="""
                            Number of careers that can be affected
                            """, tunable_type=int, minimum=0, default=1)))), locked_args={'id_type': CareerLootOp.CAREER_ALL}), default='career_reference')}

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value, *args, **kwargs):
        if value.career.id_type is CareerLootOp.CAREER_REFERENCE:
            career = value.career.reference
            for op in value.operations:
                if op.operation_type is CareerLootOp.OP_JOIN and op.level_to_join is not None and not isinstance(op.level_to_join, int) and op.level_to_join.career is not career:
                    logger.error('CareerLootOp tuning error - Mismatched career level and career: The level_to_join field {} does not belong to the career {} in {}.', op.level_to_join, career, instance_class)

    FACTORY_TUNABLES = {'operations': TunableList(description="""
            A list of career loot ops.
            """, tunable=TunableVariant(description="""
                What the Sim will get with this op.
                """, performance=TunableTuple(description="""
                    The tuned amount will be applied to the relevant career's
                    performance statistic.
                    """, amount=Tunable(description="""
                        The amount to apply to the career's performance statistic.
                        Can be negative.
                        """, tunable_type=float, default=0), locked_args={'operation_type': OP_PERFORMANCE}), money=TunableTuple(description="""
                    A tuned amount of money, as a multiple of the current
                    career's simoleons per hour, for the Sim to get.
                    """, hour_multiplier=Tunable(description="""
                        The multiplier on the career's simoleons per hour.
                        """, tunable_type=float, default=0), locked_args={'operation_type': OP_MONEY}), fine=TunableTuple(description="""
                    A tuned amount of money, as a multiple of the current
                    career's simoleons per hour, the Sim will have removed
                    from their funds.  If the Sim does not have funds to cover
                    the fine, their account will be depleted.
                    """, hour_multiplier=Tunable(description="""
                        The multiplier on the career's simoleons per hour.
                        """, tunable_type=float, default=0), locked_args={'operation_type': OP_FINE}), retire=TunableTuple(description="""
                    Retire the Sim from the career. The career will provide a
                    daily pension until death. All other careers will be quit.
                    """, locked_args={'operation_type': OP_RETIRE}), pto=TunableTuple(description="""
                    The amount to apply to the career's pto statistic.
                    Can be negative.
                    """, amount=Tunable(description="""
                        The amount to apply to the career's performance statistic.
                        Can be negative.
                        """, tunable_type=float, default=0), locked_args={'operation_type': OP_PTO}), take_day_off=TunableTuple(description="""
                    Take off the next work period.  If you want it to consume PTO
                    then you must also use a pto operation.
                    """, reason=TunableEnumEntry(description="""
                        The reason for taking day off.
                        """, tunable_type=CareerTimeOffReason, default=CareerTimeOffReason.NO_TIME_OFF), locked_args={'operation_type': OP_TAKE_DAY_OFF}), promote=TunableTuple(description="""
                    Promote the Sim on the career.
                    """, levels_to_promote=TunableRange(description="""
                        The number of levels to promote the Sim.
                        """, tunable_type=int, minimum=1, default=1), allow_branch_popup_for_npc=Tunable(description="""
                        Whether or not to show branch selection for NPC when promoting
                        """, tunable_type=bool, default=False), reason=OptionalTunable(description="""
                        If specified, this will be used as the reason for the promotion/demotion.
                        """, tunable=TunableEnumEntry(description='The reason for the promotion/demotion.', tunable_type=CareerPromotionReason, default=CareerPromotionReason.NONE)), locked_args={'operation_type': OP_PROMOTE}), demote=TunableTuple(description="""
                    Promote the Sim on the career.
                    """, levels_to_demote=TunableRange(description="""
                        The number of levels to demote the Sim.
                        """, tunable_type=int, minimum=1, default=1), locked_args={'operation_type': OP_DEMOTE}), fire=TunableTuple(description="""
                    Fire the Sim from the career.
                    """, clear_history=Tunable(description="""
                        If checked, clear out the work history so when the Sim
                        gets the same career they start over.
                        """, tunable_type=bool, default=False), show_notification=Tunable(description="""
                        If checked then the appropriate \"You got Fired\" notification will be displayed. Only set this
                        to False if you plan on handling the notification with a loot or something else. 
                        
                        Example:
                        High School needed different strings for droping out and graduating early, so the different
                        strings were handled as loot dialogs.
                        """, tunable_type=bool, default=True), locked_args={'operation_type': OP_FIRE}), quit=TunableTuple(description="""
                    Have the specified Sim quit their career. 
                    """, show_notification=Tunable(description="""
                        If checked then the appropriate \"Sim just Quit\" notification will be displayed. Only set this
                        to False if you plan on handling the notification with a loot or something else. 
                
                        Example:
                        High School needed different strings for dropping out and graduating early, so the different
                        strings were handled as loot dialogs.
                        """, tunable_type=bool, default=True), locked_args={'operation_type': OP_QUIT}), lay_off=TunableTuple(description="""
                    Lay off the specified Sim from their career. 
                    """, show_notification=Tunable(description="""
                        If checked then the appropriate \"Sim was just laid off\" notification will be displayed. Only set this
                        to False if you plan on handling the notification with a loot or something else. 
            
                        Example:
                        High School needed different strings for dropping out and graduating early, so the different
                        strings were handled as loot dialogs.
                        """, tunable_type=bool, default=True), locked_args={'operation_type': OP_LAY_OFF}), join=TunableTuple(description="""
                    Have the specified Sim join the career.
                    """, level_to_join=OptionalTunable(description="""
                        The level to have the Sim join at. It can be either
                        a specific number of levels to increase on join or a 
                        reference to a specific CareerLevel.
                        """, tunable=TunableVariant(description="""
                            Variant for how you want to specify the career level,
                            either by int or by specific career level reference.
                            """, increase=TunableRange(description="""
                                A specific number of levels to increase the
                                career at the point when the career is joined.
                                """, tunable_type=int, minimum=1, default=1), level_reference=TunableReference(description="""
                                A specific CareerLevel to join the career at.
                                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_LEVEL), pack_safe=True), from_participant=TunableEnumEntry(description="""
                                Get the level from a participant.
                                """, tunable_type=ParticipantTypeSingle, default=ParticipantType.Actor), default='increase')), show_confirmation_dialog=Tunable(description="""
                        If checked and Sim is in other careers or is retired, 
                        prompt the player to confirm joining the new career. 
                        
                        If accepted, Sim will automatically quit other careers 
                        and unretire. If canceled, nothing happens and new 
                        career isn't added.
                        """, tunable_type=bool, default=False), locked_args={'operation_type': OP_JOIN}), clear_assignments=TunableTuple(description="""
                    Clear all assignments for the career.
                    """, locked_args={'operation_type': OP_CLEAR_ASSIGNMENTS}), default='performance')), 'notification': OptionalTunable(description="""
            If career is modified, displays a dialog to the user. (Mostly used for NPC careers)
            The notification will have access to the career name as a localization token. e.g. {1.String} 
            """, tunable=TunableUiDialogNotificationSnippet()), 'verify_tunable_callback': _verify_tunable_callback}

    def __init__(self, career, operations, notification, **kwargs):
        super().__init__(**kwargs)
        self.career = career
        self.operations = operations
        self.notification = notification

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if subject is None:
            return
        for career in self._get_careers(subject, resolver):
            if career is None or career.is_visible_career:
                self._apply_to_career(subject, career, resolver)
                if self.notification is not None:
                    career_name = career._current_track.get_career_name(subject)
                    dialog = self.notification(subject, resolver=resolver)
                    dialog.show_dialog(additional_tokens=(career_name,))

    def _apply_to_career(self, sim_info, career, resolver):
        for op in self.operations:
            if op.operation_type == CareerLootOp.OP_PERFORMANCE:
                career.add_work_performance(op.amount, interaction=resolver.interaction)
                career.resend_career_data()
            elif op.operation_type == CareerLootOp.OP_MONEY or op.operation_type == CareerLootOp.OP_FINE:
                money = op.hour_multiplier*career.get_hourly_pay()
                sim = sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
                if op.operation_type == CareerLootOp.OP_MONEY:
                    sim_info.household.funds.add(money, Consts_pb2.TELEMETRY_MONEY_CAREER, sim)
                else:
                    sim_info.household.funds.try_remove(money, Consts_pb2.TELEMETRY_MONEY_CAREER, sim, require_full_amount=False)
            elif op.operation_type == CareerLootOp.OP_RETIRE:
                sim_info.career_tracker.retire_career(career.guid64)
            elif op.operation_type == CareerLootOp.OP_PTO:
                career.add_pto(op.amount)
                career.resend_career_data()
            elif op.operation_type == CareerLootOp.OP_TAKE_DAY_OFF:
                career.request_day_off(op.reason)
            elif op.operation_type == CareerLootOp.OP_PROMOTE:
                career.promote(levels_to_promote=op.levels_to_promote, allow_branch_popup_for_npc=op.allow_branch_popup_for_npc, reason=op.reason)
            elif op.operation_type == CareerLootOp.OP_DEMOTE:
                career.demote(levels_to_demote=op.levels_to_demote)
            elif op.operation_type == CareerLootOp.OP_FIRE:
                career.fire(show_notification=op.show_notification)
                if op.clear_history:
                    sim_info.career_tracker.clear_career_history(career.guid64, career.current_track_tuning.guid64)
                    if op.operation_type == CareerLootOp.OP_QUIT:
                        career.quit_career(post_quit_msg=op.show_notification)
                    elif op.operation_type == CareerLootOp.OP_LAY_OFF:
                        career.lay_off(post_lay_off_msg=op.show_notification)
                    elif op.operation_type == CareerLootOp.OP_JOIN:
                        if career is None:
                            career_reference = self.career.reference(sim_info)
                            if isinstance(op.level_to_join, ParticipantTypeSingle):
                                career_sim_info = resolver.get_participant(op.level_to_join)
                                if career_sim_info is None or not career_sim_info.is_sim:
                                    logger.error('{} is not a valid sim.', op.level_to_join)
                                    return
                                participant_career_tracker = career_sim_info.career_tracker
                                if participant_career_tracker is None:
                                    logger.error('{} does not have a CareerTracker.', career_sim_info)
                                    return
                                participant_career = participant_career_tracker.get_career_by_uid(career_reference.guid64)
                                if participant_career is None:
                                    logger.error('{} does not have a career of type {}.', career_sim_info, career_reference)
                                    return
                                sim_info.career_tracker.add_career(career_reference, show_confirmation_dialog=op.show_confirmation_dialog, user_level_override=participant_career.current_level_tuning.level)
                            elif isinstance(op.level_to_join, int):
                                sim_info.career_tracker.add_career(career_reference, show_confirmation_dialog=op.show_confirmation_dialog, user_level_override=op.level_to_join)
                            else:
                                sim_info.career_tracker.add_career(career_reference, show_confirmation_dialog=op.show_confirmation_dialog, career_level_override=op.level_to_join)
                            if op.operation_type == CareerLootOp.OP_CLEAR_ASSIGNMENTS:
                                career.clear_career_assignments()
                                career.resend_career_data()
                    elif op.operation_type == CareerLootOp.OP_CLEAR_ASSIGNMENTS:
                        career.clear_career_assignments()
                        career.resend_career_data()
            elif op.operation_type == CareerLootOp.OP_QUIT:
                career.quit_career(post_quit_msg=op.show_notification)
            elif op.operation_type == CareerLootOp.OP_LAY_OFF:
                career.lay_off(post_lay_off_msg=op.show_notification)
            elif op.operation_type == CareerLootOp.OP_JOIN:
                if career is None:
                    career_reference = self.career.reference(sim_info)
                    if isinstance(op.level_to_join, ParticipantTypeSingle):
                        career_sim_info = resolver.get_participant(op.level_to_join)
                        if career_sim_info is None or not career_sim_info.is_sim:
                            logger.error('{} is not a valid sim.', op.level_to_join)
                            return
                        participant_career_tracker = career_sim_info.career_tracker
                        if participant_career_tracker is None:
                            logger.error('{} does not have a CareerTracker.', career_sim_info)
                            return
                        participant_career = participant_career_tracker.get_career_by_uid(career_reference.guid64)
                        if participant_career is None:
                            logger.error('{} does not have a career of type {}.', career_sim_info, career_reference)
                            return
                        sim_info.career_tracker.add_career(career_reference, show_confirmation_dialog=op.show_confirmation_dialog, user_level_override=participant_career.current_level_tuning.level)
                    elif isinstance(op.level_to_join, int):
                        sim_info.career_tracker.add_career(career_reference, show_confirmation_dialog=op.show_confirmation_dialog, user_level_override=op.level_to_join)
                    else:
                        sim_info.career_tracker.add_career(career_reference, show_confirmation_dialog=op.show_confirmation_dialog, career_level_override=op.level_to_join)
                    if op.operation_type == CareerLootOp.OP_CLEAR_ASSIGNMENTS:
                        career.clear_career_assignments()
                        career.resend_career_data()
            elif op.operation_type == CareerLootOp.OP_CLEAR_ASSIGNMENTS:
                career.clear_career_assignments()
                career.resend_career_data()

    def _is_valid_career(self, career, career_filters):
        if career_filters.blacklist_categories is not None and len(career_filters.blacklist_categories) > 0 and career.career_category in career_filters.blacklist_categories:
            if career_filters.whitelist is not None and len(career_filters.whitelist) > 0 and type(career) in career_filters.whitelist:
                return True
            return False
        if career_filters.blacklist is not None and type(career) in career_filters.blacklist:
            return False
        if career_filters.allow_invisible_careers:
            return True
        return career.is_visible_career

    def _is_career_valid_list(self, career, whitelist):
        if whitelist is not None and len(whitelist) > 0:
            return type(career) in whitelist
        return True

    def _is_valid_user_level(self, career, user_level):
        if not user_level:
            return True
        return user_level.lower_bound <= career.user_level <= user_level.upper_bound

    def _apply_filters(self, careers):
        filtered_careers = {}
        career_filters = self.career.career_filters
        for (career_id, career) in careers.items():
            if self._is_valid_career(career, career_filters) and self._is_career_valid_list(career, career_filters.whitelist) and self._is_valid_user_level(career, career_filters.user_level):
                filtered_careers[career_id] = career
        limit_careers = career_filters.limit_careers
        if limit_careers is not None and limit_careers < len(filtered_careers) and len(filtered_careers) > 0:
            filtered_career_ids = random.sample(list(filtered_careers.keys()), limit_careers)
            filtered_careers = {key: filtered_careers[key] for key in filtered_career_ids}
        return filtered_careers

    def _get_careers(self, sim_info, interaction):
        careers = sim_info.careers
        if self.career.id_type == CareerLootOp.CAREER_REFERENCE:
            career_ids = (self.career.reference.guid64,)
        elif self.career.id_type == CareerLootOp.CAREER_PARTICIPANT:
            career_ids = interaction.get_participants(self.career.participant)
        elif self.career.id_type == CareerLootOp.CAREER_ALL:
            if self.career.career_filters is not None:
                careers = self._apply_filters(careers)
            career_ids = careers
        return tuple(careers.get(career_id) for career_id in career_ids if career_id)

class CareerStayLateOp(BaseLootOperation):
    FACTORY_TUNABLES = {'stay_late_extension_override': OptionalTunable(description="""
            If enabled, extends the active work shift by the tuned amount.
            If disabled, the Stay Late Extension tuning on the Career Tuning
            is used instead.
            """, tunable=TunableSimMinute(default=120, minimum=0))}

    def __init__(self, stay_late_extension_override, **kwargs):
        super().__init__(**kwargs)
        self.stay_late_extension_override = stay_late_extension_override

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if subject is None:
            return
        career_tracker = subject.career_tracker
        if career_tracker is None:
            logger.error('Career Stay Late Op called on {}, who does not have a CareerTracker. This should only be called on a sim who is currently at work.', subject)
            return
        career = career_tracker.get_at_work_career()
        if career is None:
            logger.error('Career Stay Late Op called on {}, who is not currently at work.', subject)
            return
        career.extend_career_session(stay_late_extension_override=self.stay_late_extension_override)

