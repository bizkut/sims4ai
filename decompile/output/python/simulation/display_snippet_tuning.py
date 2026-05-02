# Decompiled with unpyc3
from collections import namedtuple
from event_testing.resolver import InteractionResolver
from event_testing.tests import TunableTestSetWithTooltip
from interactions import ParticipantTypeSim
from interactions.base.picker_interaction import PickerSuperInteraction
from interactions.utils.display_mixin import get_display_mixin
from interactions.utils.localization_tokens import LocalizationTokens
from interactions.utils.tunable import TunableContinuation
from sims.university.university_scholarship_tuning import ScholarshipMaintenaceType, ScholarshipEvaluationType, MeritEvaluation
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableEnumFlags, TunableList, TunableTuple, TunableReference, Tunable, TunableRange, TunableVariant, OptionalTunable, AutoFactoryInit, HasTunableSingletonFactory
from sims4.tuning.tunable_base import GroupNames, ExportModes
from sims4.utils import flexmethod
from singletons import DEFAULT
from ui.ui_dialog_picker import TunablePickerDialogVariant, ObjectPickerTuningFlags, BasePickerRow
import enum
import event_testing
import services
import sims4.tuning
logger = sims4.log.Logger('Display Snippet', default_owner='shipark')
SnippetDisplayMixin = get_display_mixin(use_string_tokens=True, has_description=True, has_icon=True, has_tooltip=True, enabled_by_default=True, has_secondary_icon=True, export_modes=ExportModes.All)

class DisplaySnippet(SnippetDisplayMixin, metaclass=sims4.tuning.instances.HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET)):
    pass

class ScholarshipAmountEnum(enum.Int, export=False):
    FIXED_AMOUNT = 0
    EVALUATION_TYPE = 1

class Scholarship(DisplaySnippet):

    @classmethod
    def _verify_tuning_callback(cls):
        if not cls._display_data.instance_display_name:
            logger.error("Scholarships require a display name, but scholarship ({})'s display name has a None value.", str(cls))
        if not cls._display_data.instance_display_description:
            logger.error("Scholarships require a display description, but scholarship ({})'s display description has a None value.", str(cls))
        if not cls._display_data.instance_display_icon:
            logger.error("Scholarships require a display icon, but scholarship ({})'s display icon has a None value.", str(cls))

    INSTANCE_TUNABLES = {'evaluation_type': ScholarshipEvaluationType.TunableFactory(description="""
            The evaluation type used by this scholarship.
            """), 'maintenance_type': ScholarshipMaintenaceType.TunableFactory(description="""
            The maintenance requirement of this scholarship.
            """), 'amount': TunableVariant(description="""
            If fixed_amount, use the tuned value when receiving the scholarship.
            If evaluation_type, use the evaluation type to determine what the value of 
            the scholarship should be. 
            """, fixed_amount=TunableTuple(amount=TunableRange(description="""
                    The amount of money to award a Sim if they receive this scholarship.
                    """, tunable_type=int, default=50, minimum=1), locked_args={'amount_enum': ScholarshipAmountEnum.FIXED_AMOUNT}), evaluation_type=TunableTuple(locked_args={'amount_enum': ScholarshipAmountEnum.EVALUATION_TYPE}))}

    @classmethod
    def verify_tuning_callback(cls):
        if cls.amount.amount_enum == ScholarshipAmountEnum.EVALUATION_TYPE and not isinstance(cls.evaluation_type, MeritEvaluation):
            logger.error('Scholarship ({}) specified its value to be determined                    by use-evaluation-type, but evaluation type ({}) does not support                    dynamic value generation.', cls, cls.evaluation_type)

    @classmethod
    def get_value(cls, sim_info):
        if cls.amount.amount_enum == ScholarshipAmountEnum.FIXED_AMOUNT:
            return cls.amount.amount
        else:
            return cls.evaluation_type.get_value(sim_info)

class Organization(DisplaySnippet):
    INSTANCE_TUNABLES = {'progress_statistic': TunableReference(description="""
            The Ranked Statistic represents Organization Progress.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RankedStatistic', export_modes=ExportModes.All), 'hidden': Tunable(description="""
            If True, then the organization is hidden from the organization panel.
            """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'organization_task_data': TunableList(description="""
            List of possible tested organization tasks that can be offered to 
            active organization members.
            """, tunable=TunableTuple(description="""
                Tuple of test and aspirations that is run on activating
                organization tasks.
                """, tests=event_testing.tests.TunableTestSet(description="""
                   Tests run when the task is activated. If tests do not pass,
                   the tasks are not considered for assignment.
                   """), organization_task=TunableReference(description="""
                    An aspiration to use for task completion.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions='AspirationOrganizationTask'))), 'organization_filter': TunableReference(description="""
            Terms to add a member to the Organization's membership list.
            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',)), 'no_events_are_scheduled_string': OptionalTunable(description="""
            If enabled and the organization has no scheduled events, this text
            will be displayed in the org panel background.
            """, tunable=TunableLocalizedString(description="""
                The string to show in the organization panel if there are no scheduled
                events.
                """))}

snippet_override_data = namedtuple('SnippetDisplayData', ('display_name', 'display_description', 'display_tooltip', 'display_icon'))

class _DisplaySnippetTextOverrides(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'display_name_override': OptionalTunable(description="""
            If enabled, the localized name override for each display snippet in 
            the list. 
            """, tunable=TunableLocalizedStringFactory(description="""
                The localized name override for each display snippet in 
                the list. 
                """)), 'display_description_override': OptionalTunable(description="""
            If enabled, the localized description override for each display 
            snippet in the list. 
            """, tunable=TunableLocalizedStringFactory(description="""
                The localized description override for each display snippet in 
                the list. 
                """)), 'display_tooltip_override': OptionalTunable(description="""
            If enabled, the localized tooltip override for each display 
            snippet in the list. 
            """, tunable=TunableLocalizedStringFactory(description="""
               The localized tooltip override for each display snippet in the 
               list. 
               """))}

    def __call__(self, original_snippet):
        name = self.display_name_override if self.display_name_override is not None else original_snippet.display_name
        description = self.display_description_override if self.display_description_override is not None else original_snippet.display_description
        tooltip = self.display_tooltip_override if self.display_tooltip_override is not None else original_snippet.display_tooltip
        return snippet_override_data(display_name=name, display_description=description, display_tooltip=tooltip, display_icon=original_snippet.display_icon)

class _PickerDisplaySnippet(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'display_snippet': TunableReference(description="""
            A display snippet that holds the display data that will
            populate the row in the picker.
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions='DisplaySnippet', allow_none=False), 'loot_on_selected': TunableList(description="""
            A list of loot actions that will be applied to the subject Sim.
            """, tunable=TunableReference(description="""
                A loot action applied to the subject Sim.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), 'tests': TunableTestSetWithTooltip(description="""
            Test set that must pass for this snippet to be available.
            NOTE: A tooltip test result will take priority over any
            instance display tooltip tuned in the display snippet.
            
            ID of the snippet will be the PickedItemID participant
            """), 'display_snippet_text_tokens': LocalizationTokens.TunableFactory(description="""
            Localization tokens passed into the display snippet text fields.
            These will be appended to the list of tokens when evaluating 
            strings for this snippet. 
            """, tuning_group=GroupNames.PICKERTUNING)}

    def test(self, resolver):
        return self.tests.run_tests(resolver, search_for_tooltip=True)

class DisplaySnippetPickerSuperInteraction(PickerSuperInteraction):
    INSTANCE_TUNABLES = {'picker_dialog': TunablePickerDialogVariant(description="""
            The item picker dialog.
            """, available_picker_flags=ObjectPickerTuningFlags.ITEM, tuning_group=GroupNames.PICKERTUNING), 'subject': TunableEnumFlags(description="""
            To whom 'loot on selected' should be applied.
            """, enum_type=ParticipantTypeSim, default=ParticipantTypeSim.Actor, tuning_group=GroupNames.PICKERTUNING), 'display_snippets': TunableList(description="""
            The list of display snippets available to select and paired loot actions
            that will run if selected.
            """, tunable=_PickerDisplaySnippet.TunableFactory(description="""
                Display snippet available to select.
                """), tuning_group=GroupNames.PICKERTUNING), 'display_snippet_text_tokens': LocalizationTokens.TunableFactory(description="""
            Localization tokens passed into the display snippet text fields.
            
            When acting on the individual items within the snippet list, the 
            following text tokens will be appended to this list of tokens (in 
            order):
            0: snippet instance display name
            1: snippet instance display description
            2: snippet instance display tooltip
            3: tokens tuned alongside individual snippets within the snippet list
            """, tuning_group=GroupNames.PICKERTUNING), 'display_snippet_text_overrides': OptionalTunable(description="""
            If enabled, display snippet text overrides for all snippets 
            to be displayed in the picker. 
            
            Can be used together with the display snippet text tokens to 
            act as text wrappers around the existing snippet display data.
            """, tunable=_DisplaySnippetTextOverrides.TunableFactory(description="""
                Display snippet text overrides for all snippets to be displayed
                in the picker. 
            
                Can be used together with the display snippet text tokens to 
                act as text wrappers around the existing snippet display data.
                """), tuning_group=GroupNames.PICKERTUNING), 'continuations': TunableList(description="""
            List of continuations to push when a snippet is selected.
            
            ID of the snippet will be the PickedItemID participant in the 
            continuation.
            """, tunable=TunableContinuation(), tuning_group=GroupNames.PICKERTUNING), 'run_continuations_on_no_selection': Tunable(description="""
            Checked, runs continuations regardless if anything is selected.
            Unchecked, continuations are only run if something is selected.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.PICKERTUNING)}

    @classmethod
    def has_valid_choice(cls, target, context, **kwargs):
        snippet_count = 0
        for _ in cls.picker_rows_gen(target, context, **kwargs):
            snippet_count += 1
            if snippet_count >= cls.picker_dialog.min_selectable:
                return True
        return False

    def _run_interaction_gen(self, timeline):
        self._show_picker_dialog(self.sim, target_sim=self.sim)
        return True
        yield

    @flexmethod
    def picker_rows_gen(cls, inst, target, context, **kwargs):
        inst_or_cls = inst if inst is not None else cls
        target = target if target is not DEFAULT else inst.target
        context = context if context is not DEFAULT else inst.context
        resolver = InteractionResolver(cls, inst, target=target, context=context)
        general_tokens = inst_or_cls.display_snippet_text_tokens.get_tokens(resolver)
        overrides = inst_or_cls.display_snippet_text_overrides
        index = 0
        for display_snippet_data in inst_or_cls.display_snippets:
            display_snippet = display_snippet_data.display_snippet
            resolver = InteractionResolver(cls, inst, target=target, context=context, picked_item_ids={display_snippet.guid64})
            test_result = display_snippet_data.test(resolver)
            is_enable = test_result.result
            if is_enable or test_result.tooltip is not None:
                snippet_default_tokens = (display_snippet.display_name(*general_tokens) if display_snippet.display_name is not None else None, display_snippet.display_description(*general_tokens) if display_snippet.display_description is not None else None, display_snippet.display_tooltip(*general_tokens) if display_snippet.display_tooltip is not None else None)
                snippet_additional_tokens = display_snippet_data.display_snippet_text_tokens.get_tokens(resolver)
                tokens = general_tokens + snippet_default_tokens + snippet_additional_tokens
                display_snippet = overrides(display_snippet_data.display_snippet)
                tooltip = None if not overrides is not None or test_result.tooltip is None else lambda *_, tooltip=test_result.tooltip: tooltip(*tokens)
                tooltip = None if display_snippet.display_tooltip is None else lambda *_, tooltip=display_snippet.display_tooltip: tooltip(*tokens)
                row = BasePickerRow(is_enable=is_enable, name=display_snippet.display_name(*tokens), icon=display_snippet.display_icon, tag=index, row_description=display_snippet.display_description(*tokens), row_tooltip=tooltip)
                yield row
            index += 1

    def _on_display_snippet_selected(self, picked_choice, **kwargs):
        resolver = self.get_resolver(**kwargs)
        for loot_on_selected in self.display_snippets[picked_choice].loot_on_selected:
            loot_on_selected.apply_to_resolver(resolver)

    def on_choice_selected(self, picked_choice, **kwargs):
        if picked_choice is None:
            if self.run_continuations_on_no_selection:
                for continuation in self.continuations:
                    self.push_tunable_continuation(continuation)
            return
        display_snippet = self.display_snippets[picked_choice].display_snippet
        picked_item_set = {display_snippet.guid64}
        self._on_display_snippet_selected(picked_choice, picked_item_ids=picked_item_set)
        for continuation in self.continuations:
            self.push_tunable_continuation(continuation, picked_item_ids=picked_item_set)

