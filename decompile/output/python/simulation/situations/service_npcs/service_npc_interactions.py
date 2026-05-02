# Decompiled with unpyc3
from event_testing.results import TestResult
from interactions.base.picker_interaction import PickerSuperInteraction
from interactions.utils.tunable_icon import TunableIconAllPacks
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString, LocalizationHelperTuning
from sims4.resources import CompoundTypes
from sims4.tuning.tunable import TunableReference, TunableList, TunableTuple, TunableVariant, Tunable, TunableEnumEntry, OptionalTunable
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import flexmethod
from situations.service_npcs.service_npc_tuning import ServiceNpcHireable
from tag import Tag
import event_testing
import services
import sims4.resources
import ui

class PickServiceNpcSuperInteraction(PickerSuperInteraction):
    INSTANCE_TUNABLES = {'service_npcs': TunableList(description="""
            A list of the service npcs that will show up in the dialog picker
            """, tunable=TunableTuple(description="""
                Tuple of service npcs data about those NPCs being pickable.
                """, service_npc=TunableReference(description="""
                    The service npcs that will show up in the picker.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SERVICE_NPC), class_restrictions=(ServiceNpcHireable,), pack_safe=True), already_hired_tooltip=TunableLocalizedStringFactory(description="""
                    Tooltip that displays if the service has already been
                    hired.
                    """), tests=event_testing.tests.TunableGlobalTestSet(description="""
                    A set of tests that determine if this service npc will show up
                    as available or greyed out in the picker.
                    """), tag_list=TunableList(description="""
                    Tags to be filtered by.
                    """, tunable=TunableEnumEntry(tunable_type=Tag, default=Tag.INVALID), unique_entries=True)), tuning_group=GroupNames.PICKERTUNING), 'non_service_npcs': TunableList(description="""
            A List of non service NPCs that can be hired using the
            'Hire A Service' UI.
            """, tunable=TunableTuple(description="""
                The Data needed to display the non service NPC in the 
                'Hire A Service' UI.
                """, icon=TunableIconAllPacks(description="""
                    The icon to be displayed in 'Hire a Service' UI
                    """, tuning_group=GroupNames.UI), name=TunableLocalizedStringFactory(description="""
                    The name to be displayed for this NPC in the 'Hire a Service'
                    UI.
                    """), cost_string=TunableVariant(description="""
                    When enabled, the tuned string will be shown as the cost
                    of hiring this NPC.
                    """, cost_amount=Tunable(description="""
                        """, tunable_type=int, default=0), no_cost_string=TunableLocalizedStringFactory(description="""
                        The description to be used for this NPC in the 
                        if there isn't a cost associated with it
                        """), locked_args={'disabled': None}, default='disabled'), hire_interaction=TunableReference(description="""
                    The affordance to push the sim making the call when hiring this
                    service npc from a picker dialog from the phone.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), tests=event_testing.tests.TunableGlobalTestSet(description="""
                    A set of global tests that are always run before other tests. All
                    tests must pass in order for the interaction to run.
                    """), free_service_traits=TunableList(description="""
                    If any Sim in the household has one of these traits, the 
                    non service npc will be free.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), unique_entries=True), tag_list=TunableList(description="""
                    Tags to be filtered by.
                    """, tunable=TunableEnumEntry(tunable_type=Tag, default=Tag.INVALID), unique_entries=True))), 'display_price_flat_rate': TunableLocalizedStringFactory(description="""
            Formatting for cost of the service if it has just a one time flat fee.
            Parameters: 0 is flat rate cost of the service
            """, tuning_group=GroupNames.PICKERTUNING), 'display_price_hourly_cost': TunableLocalizedStringFactory(description="""
            Formatting for cost of the service if it is purely hourly
            Parameters: 0 is hourly cost of the service
            """, tuning_group=GroupNames.PICKERTUNING), 'display_price_fee_and_hourly_cost': TunableLocalizedStringFactory(description="""
            Formatting for cost of the service if it has an upfront cost AND an
            hourly cost
            Parameters: 0 is upfront cost of service. 1 is hourly cost of service
            """, tuning_group=GroupNames.PICKERTUNING), 'display_price_free': TunableLocalizedString(description="""
            Description text if the service has zero upfront cost and zero hourly cost.
            """, tuning_group=GroupNames.PICKERTUNING)}

    def _run_interaction_gen(self, timeline):
        self._show_picker_dialog(self.sim, target_sim=self.sim)
        return True
        yield

    class _ServiceNpcRecurringPair:

        def __init__(self, service_npc_type, recurring):
            self.service_npc_type = service_npc_type
            self.recurring = recurring
            self.__name__ = '{} recurring: {}'.format(self.service_npc_type, self.recurring)

    @flexmethod
    def picker_rows_gen(cls, inst, target, context, **kwargs):
        inst_or_cls = cls if inst is None else inst
        service_npc_data_tuples = [service_npc_data for service_npc_data in inst_or_cls.service_npcs]
        household = context.sim.household
        for service_npc_data in service_npc_data_tuples:
            service_npc_type = service_npc_data.service_npc
            service_record = household.get_service_npc_record(service_npc_type.guid64, add_if_no_record=False)
            is_enabled = service_record is None or not service_record.hired
            if not is_enabled:
                tooltip = service_npc_data.already_hired_tooltip
            else:
                tooltip = None
            allows_recurring = service_npc_type._recurring is not None
            strictly_recurring = False if not allows_recurring else service_npc_type._recurring.one_time_name is None
            if strictly_recurring:
                display_name = service_npc_type.display_name if service_npc_type._recurring.recurring_name is None else service_npc_type._recurring.recurring_name
                tag = PickServiceNpcSuperInteraction._ServiceNpcRecurringPair(service_npc_type, recurring=True)
            else:
                display_name = service_npc_type.display_name if not allows_recurring else service_npc_type._recurring.one_time_name
                tag = PickServiceNpcSuperInteraction._ServiceNpcRecurringPair(service_npc_type, recurring=False)
            if any(sim.trait_tracker.has_any_trait(service_npc_type.free_service_traits) for sim in household.sim_info_gen()):
                display_description = inst_or_cls.display_price_free
            elif not service_npc_type.cost_up_front > 0 and service_npc_type.cost_hourly > 0:
                display_description = inst_or_cls.display_price_fee_and_hourly_cost(service_npc_type.cost_up_front, service_npc_type.cost_hourly)
            elif service_npc_type.cost_up_front > 0:
                display_description = inst_or_cls.display_price_flat_rate(service_npc_type.cost_up_front)
            elif service_npc_type.cost_hourly > 0:
                display_description = inst_or_cls.display_price_hourly_cost(service_npc_type.cost_hourly)
            else:
                display_description = inst_or_cls.display_price_free
            resolver = inst_or_cls.get_resolver(target, context, inst_or_cls, search_for_tooltip=True)
            result = service_npc_data.tests.run_tests(resolver, search_for_tooltip=True)
            is_enabled = result == TestResult.TRUE
            tooltip = result.tooltip
            if not (not is_enabled or not is_enabled) and tooltip is None:
                continue
            tag_list = None
            tag_list = service_npc_data.tag_list
            row = ui.ui_dialog_picker.ObjectPickerRow(is_enable=is_enabled, name=display_name, icon=service_npc_type.icon, row_description=display_description, tag=tag, tag_list=tag_list, row_tooltip=tooltip)
            yield row
            if not (not len(service_npc_data.tag_list) > 0 or not allows_recurring) and not strictly_recurring:
                tag = PickServiceNpcSuperInteraction._ServiceNpcRecurringPair(service_npc_type, recurring=True)
                tag_list = None
                tag_list = service_npc_data.tag_list
                row = ui.ui_dialog_picker.ObjectPickerRow(is_enable=is_enabled, name=service_npc_type._recurring.recurring_name, icon=service_npc_type.icon, row_description=display_description, tag=tag, tag_list=tag_list)
                yield row
        for entry in cls.non_service_npcs:
            if any(sim.trait_tracker.has_any_trait(entry.free_service_traits) for sim in household.sim_info_gen()):
                cost_string = inst_or_cls.display_price_free
            else:
                cost_string = inst_or_cls._get_cost_string(entry)
            resolver = inst_or_cls.get_resolver(target, context, inst_or_cls, search_for_tooltip=True)
            result = entry.tests.run_tests(resolver, search_for_tooltip=True)
            if not result and result.tooltip is None:
                continue
            tag_list = None
            tag_list = entry.tag_list
            row = ui.ui_dialog_picker.ObjectPickerRow(is_enable=result == TestResult.TRUE, name=entry.name(), icon=entry.icon, row_description=cost_string, tag=entry, tag_list=tag_list, row_tooltip=result.tooltip)
            yield row

    @flexmethod
    def _get_cost_string(cls, inst, entry):
        cost_string = entry.cost_string
        if cost_string is None:
            return
        if isinstance(cost_string, int):
            return LocalizationHelperTuning.get_for_money(cost_string)
        return cost_string()

    def on_choice_selected(self, choice_tag, **kwargs):
        tag = choice_tag
        if tag is not None:
            if isinstance(tag, PickServiceNpcSuperInteraction._ServiceNpcRecurringPair):
                tag.service_npc_type.on_chosen_from_service_picker(self, recurring=tag.recurring)
            elif tag.hire_interaction is not None:
                push_affordance = self.generate_continuation_affordance(tag.hire_interaction)
                for aop in push_affordance.potential_interactions(self.sim, self.context):
                    aop.test_and_execute(self.context)

