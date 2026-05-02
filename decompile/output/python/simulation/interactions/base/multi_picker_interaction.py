# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from ui.ui_dialog_generic import UiDialog
    from typing import *
from interactions import ParticipantTypeSavedActor
from interactions.base.picker_interaction import PickerSuperInteraction
from interactions.utils.tunable import TunableContinuation
from sims4.tuning.tunable import OptionalTunable
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import flexmethod
from ui.ui_dialog_multi_picker import UiMultiPicker
from ui.ui_dialog_notification import UiDialogNotification

class MultiPickerInteraction(PickerSuperInteraction):
    INSTANCE_TUNABLES = {'picker_dialog': UiMultiPicker.TunableFactory(description="""
           Tuning for the ui multi picker. 
           """, tuning_group=GroupNames.PICKERTUNING), 'continuation': OptionalTunable(description="""
            If enabled, you can tune a continuation to be pushed on successfully editing.
            Do not use PickedObjects or PickedSims as we are not setting those
            directly.
            Exception: Customize Object Multi Picker's continuation can use PickedObjects.
            """, tunable=TunableContinuation(description="""
                If specified, a continuation to push.
                """), tuning_group=GroupNames.PICKERTUNING), 'success_notification': OptionalTunable(description="""
            When enabled this dialog will be displayed when the multi picker
            is accepted and has changes new information.
            """, tunable=UiDialogNotification.TunableFactory(description="""
                The notification that is displayed when a multi picker interaction
                is accepted with new information.
                """), tuning_group=GroupNames.PICKERTUNING), 'cancel_continuation': OptionalTunable(description="""
            If enabled, you can tune a continuation to be pushed on cancelling the dialog.
            Do not use PickedObjects or PickedSims as we are not setting those
            directly.
            """, tunable=TunableContinuation(description="""
                If specified, a continuation to push.
                """), tuning_group=GroupNames.PICKERTUNING)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.picked_item_ids = set()

    def _run_interaction_gen(self, timeline):
        self._show_picker_dialog(self.sim, target_sim=self.sim, target=self.target)
        return True
        yield

    @flexmethod
    def picker_rows_gen(cls, inst, target, context, **kwargs):
        return ()

    def _on_picker_selected(self, dialog):
        tag_obj = dialog.get_single_result_tag()
        self.on_choice_selected(tag_obj, picker_dialog=dialog, ingredient_check=dialog.ingredient_check, prepped_ingredient_check=dialog.prepped_ingredient_check)

    def on_choice_selected(self, choice_tag, picker_dialog=None, **kwargs):
        if choice_tag:
            self._handle_successful_editing(picker_dialog=picker_dialog)
        else:
            self._handle_unsuccessful_editing()

    def on_multi_choice_selected(self, choice_tags, **kwargs):
        if choice_tags:
            self._handle_successful_editing()
        else:
            self._handle_unsuccessful_editing()

    def _push_continuation(self):
        if self.continuation is not None:
            self.push_tunable_continuation(self.continuation)

    def _set_picked_participants(self, dialog:'UiDialog') -> 'None':
        picked_id_participants = dialog.get_picked_id_participants()
        index = 0
        for (participant, picked_object) in picked_id_participants.items():
            for (index, flag) in enumerate(list(ParticipantTypeSavedActor)):
                if participant == flag:
                    break
            self.set_saved_participant(index, picked_object)

    def _handle_successful_editing(self, picker_dialog=None):
        if self.picked_item_ids:
            self._push_picked_continuation(self.picked_item_ids)
        else:
            self._set_picked_participants(picker_dialog)
            self._push_continuation()
        if self.success_notification is not None:
            resolver = self.get_resolver()
            dialog = self.success_notification(self.sim, resolver)
            dialog.show_dialog()

    def _handle_unsuccessful_editing(self):
        if self.cancel_continuation is not None:
            self.push_tunable_continuation(self.cancel_continuation)

    def _push_picked_continuation(self, picked_item_ids):
        if self.continuation is not None:
            self.interaction_parameters['picked_item_ids'] = picked_item_ids
            self.push_tunable_continuation(self.continuation, picked_item_ids=picked_item_ids)

