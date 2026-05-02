# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from ui.ui_dialog_generic import UiDialog
    from typing import *
import distributor
from protocolbuffers import Dialog_pb2, Consts_pb2
from interactions.aop import AffordanceObjectPair
from interactions.context import InteractionContext, InteractionSource
from interactions.priority import Priority
from sims4.callback_utils import CallableList
from sims4.localization import TunableLocalizedString, LocalizationHelperTuning
from sims4.tuning.tunable import TunableReference, TunableList, OptionalTunable, TunableTuple, TunableEnumEntry, Tunable
from sims4.tuning.tunable_base import GroupNames
from ui.ui_dialog import UiDialogOkCancel, ButtonType
from ui.ui_text_input import UiTextInput
from ui.ui_tuning import MultiPickerStyle, MultiPickerFilterType
import services
import sims4.resources
logger = sims4.log.Logger('Dialog')
TEXT_INPUT_NEW_NAME = 'new_name'

class UiMultiPicker(UiDialogOkCancel):
    FACTORY_TUNABLES = {'pickers': TunableList(description="""
            A list of picker interactions to use to build pickers.
            """, tunable=TunableTuple(description="""
            
                """, picker_interaction=TunableReference(description="""
                    The interaction that will be used to generate a picker.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), disabled_tooltip=TunableLocalizedString(description="""
                    The string that will be displayed when an item in the 
                    associated picker is not available.
                    """), max_selected_tooltip=OptionalTunable(description="""
                    If enabled, show this tooltip over the disabled confirmation button 
                    when the selected items count is greater than the max selectable
                    count.
                    """, tunable=TunableLocalizedString(description="""
                        The tooltip over the confirmation button when max selectable
                        threshold is hit.
                        """)), show_header=Tunable(description="""
                    Whether to show the title/error header for this picker. This will
                    usually be true, unless you are only showing a single main picker 
                    in a multipicker.
                    """, tunable_type=bool, default=True)), tuning_group=GroupNames.PICKERTUNING), 'text_input': OptionalTunable(description="""
            If enabled then this dialog will also support a text input box.
            """, tunable=UiTextInput.TunableFactory(description="""
                The tuning for the Text Input part of the dialog.
                """, locked_args={'sort_order': 1})), 'multipicker_style': TunableEnumEntry(description="""
            The enum used to set the style of the multi-picker.
            """, tunable_type=MultiPickerStyle, default=MultiPickerStyle.DEFAULT), 'multi_picker_selection_equality': Tunable(description="""
            If checked, then the multi-picker confirmation will only be valid
            if the amount of selected items in each picker are equal. 
            """, tunable_type=bool, default=False), 'multi_selection_unequal_tooltip': OptionalTunable(description="""
            If enabled, show this tooltip over the disabled confirmation button on
            selected item count inequality between pickers.
            """, tunable=TunableLocalizedString(description="""
                    The tooltip over the confirmation button on inequality
                    in the number of selections between pickers.
                    """)), 'multipicker_filter_type': TunableEnumEntry(description="""
            The enum used to set the type of multi-picker filter.
            """, tunable_type=MultiPickerFilterType, default=MultiPickerFilterType.NO_FILTER), 'multi_picker_items_height': OptionalTunable(description="""
            If specified, the height of the pickers within the multipicker.
            """, tunable=float, disabled_name='use_default_height', disabled_value=-1)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._picker_dialogs = {}
        self._text_listeners = CallableList()
        self.existing_text = None
        self.ingredient_check = None
        self.prepped_ingredient_check = None
        self._changes_made = False
        self._picked_id_participants = {}

    def add_text_listener(self, listener):
        self._text_listeners.append(listener)

    def set_target_sim(self, target_sim):
        self.target_sim = target_sim

    def set_target(self, target):
        self.target = target

    def build_multi_picker_msg(self, picker_data, multi_picker_msg, context, combined_limits_msg=None, **kwargs):
        aop = AffordanceObjectPair(picker_data.picker_interaction, self.target, picker_data.picker_interaction, None)
        result = aop.interaction_factory(context)
        if not result:
            return (None, None)
        interaction = result.interaction
        picker_tuning = picker_data.picker_interaction.picker_dialog
        if picker_tuning.title is None:
            title = lambda *_, **__: interaction.get_name(apply_name_modifiers=False)
        else:
            title = picker_tuning.title
        dialog = picker_tuning(self._owner(), title=title, resolver=interaction.get_resolver(context=context))
        interaction._setup_dialog(dialog, **kwargs)
        dialog.add_listener(interaction._on_picker_selected)
        self._picker_dialogs[dialog.dialog_id] = dialog
        new_message = dialog.build_msg()
        multi_picker_msg.multi_picker_style = self.multipicker_style
        multi_picker_msg.multipicker_filter_type = self.multipicker_filter_type
        multi_picker_msg.multi_picker_selection_equality = self.multi_picker_selection_equality
        multi_picker_msg.multi_picker_items_height = self.multi_picker_items_height
        if self.multi_selection_unequal_tooltip is not None:
            multi_picker_msg.multi_selection_inequality_tooltip = self.multi_selection_unequal_tooltip
        multi_picker_item = multi_picker_msg.multi_picker_items.add()
        multi_picker_item.picker_data = new_message.picker_data
        multi_picker_item.picker_id = new_message.dialog_id
        if combined_limits_msg is not None:
            combined_limits_msg.picker_ids.append(new_message.dialog_id)
        if picker_data.disabled_tooltip:
            multi_picker_item.disabled_tooltip = picker_data.disabled_tooltip
        multi_picker_item.show_header = picker_data.show_header
        if picker_data.max_selected_tooltip is not None:
            multi_picker_item.max_selected_tooltip = picker_data.max_selected_tooltip
        return (dialog, interaction)

    def build_msg(self, **kwargs):
        message = super().build_msg(**kwargs)
        message.dialog_type = Dialog_pb2.UiDialogMessage.MULTI_PICKER
        if self.text_input is not None:
            (text_name, text) = self.existing_text if self.existing_text else (TEXT_INPUT_NEW_NAME, None)
            text_input_overrides = {}
            if text:
                text_input_overrides[text_name] = lambda *_, **__: LocalizationHelperTuning.get_raw_text(text)
            self.text_input.build_msg(self, message, name=text_name, text_input_overrides=text_input_overrides if text_input_overrides else None)
        context = InteractionContext(self._owner(), InteractionSource.SCRIPT, Priority.Low)
        multi_picker_msg = Dialog_pb2.UiDialogMultiPicker()
        for picker_data in self.pickers:
            self.build_multi_picker_msg(picker_data, multi_picker_msg, context)
        message.multi_picker_data = multi_picker_msg
        return message

    def on_text_input(self, text_input_name='', text_input=''):
        self._text_listeners(self, text_input_name, text_input)
        return True

    @property
    def multi_select(self):
        return False

    def _set_picked_id_participant(self, dialog:'UiDialog') -> 'None':
        if dialog.multi_picker_saved_participant is None:
            return
        result = dialog.get_single_result_tag()
        if result:
            participant = dialog.multi_picker_saved_participant
            if participant in self._picked_id_participants:
                logger.warn('Participant {} has already been set by another picker in this MultiPicker.', participant)
                return
            self._picked_id_participants[participant] = result

    def get_picked_id_participants(self) -> 'Dict[int, object]':
        return self._picked_id_participants

    def multi_picker_result(self, response_proto):
        for picker_result in response_proto.picker_responses:
            if picker_result.picker_id in self._picker_dialogs:
                dialog = self._picker_dialogs[picker_result.picker_id]
                if not self._changes_made:
                    if self._check_for_changes(dialog, picker_result.choices):
                        self._changes_made = True
                dialog.pick_results(picked_results=picker_result.choices, control_ids=picker_result.control_ids)
                self._set_picked_id_participant(dialog)
                dialog.respond(ButtonType.DIALOG_RESPONSE_OK)
        if self.existing_text and self.existing_text[1] != response_proto.text_input:
            self._changes_made = True
        self.on_text_input(text_input=response_proto.text_input)

    def _check_for_changes(self, dialog, choices):
        for (index, row) in enumerate(dialog.picker_rows):
            if row.is_selected is not (index in choices):
                return True
        return False

    def get_single_result_tag(self):
        if self.response == ButtonType.DIALOG_RESPONSE_OK and self._changes_made:
            return True
        return False

    def get_result_tags(self):
        if self.response == ButtonType.DIALOG_RESPONSE_OK and self._changes_made:
            return True
        return False

class UiCustomizeObjectMultiPicker(UiMultiPicker):
    FACTORY_TUNABLES = {'customize_object_pickers': TunableTuple(description="""
            A list of picker interactions to use to build pickers.
            """, def_picker=TunableTuple(description="""
                A definition picker for players to select a definition ID and
                send to gameplay.
                """, picker_interaction=TunableReference(description="""
                    The interaction that will be used to generate a picker.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), disabled_tooltip=TunableLocalizedString(description="""
                    The string that will be displayed when an item in the 
                    associated picker is not available.
                    """), locked_args={'max_selected_tooltip': None, 'show_header': True}), geo_mat_picker=TunableTuple(description="""
                A geometry/material picker that will generate a list of final objects
                using object definition id selected by the player and geo/mat combinations
                tuned on picker interaction.
                """, picker_interaction=TunableReference(description="""
                    The interaction that will be used to generate a geometry/material picker.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), disabled_tooltip=TunableLocalizedString(description="""
                    The string that will be displayed when an item in the 
                    associated picker is not available.
                    """), locked_args={'max_selected_tooltip': None, 'show_header': True}), tuning_group=GroupNames.PICKERTUNING)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._def_dialog = None
        self._def_interaction = None
        self._geo_mat_dialog = None
        self._geo_mat_interaction = None
        self.customized_obj_info = None

    def build_msg(self, **kwargs):
        message = super().build_msg(**kwargs)
        message.dialog_type = Dialog_pb2.UiDialogMessage.CUSTOMIZE_OBJECT_MULTI_PICKER
        context = InteractionContext(self._owner(), InteractionSource.SCRIPT, Priority.Low)
        (self._def_dialog, self._def_interaction) = self.build_multi_picker_msg(self.customize_object_pickers.def_picker, message.multi_picker_data, context)
        (self._geo_mat_dialog, self._geo_mat_interaction) = self.build_multi_picker_msg(self.customize_object_pickers.geo_mat_picker, message.multi_picker_data, context)
        return message

    def multi_picker_selection_update(self, response_item_proto):
        if response_item_proto.picker_id != self._def_dialog.dialog_id:
            return
        self._def_dialog.pick_results(response_item_proto.choices)
        obj_def = self._def_dialog.get_single_result_tag()
        if obj_def is None:
            return
        self._geo_mat_interaction.update_dialog(self._geo_mat_dialog, obj_def)
        picker_item_msg = Dialog_pb2.UiDialogMultiPickerItem()
        picker_item_msg.picker_data = self._geo_mat_dialog.build_object_picker()
        picker_item_msg.picker_id = self._geo_mat_dialog.dialog_id
        picker_item_msg.disabled_tooltip = self.customize_object_pickers.geo_mat_picker.disabled_tooltip
        distributor.system.Distributor.instance().add_event(Consts_pb2.MSG_MULTI_PICKER_CONTENT_UPDATE, picker_item_msg)

    def multi_picker_result(self, response_proto):
        super().multi_picker_result(response_proto)
        self.customized_obj_info = self._geo_mat_dialog.get_single_result_tag() + (response_proto.text_input,)
        self._changes_made = True

