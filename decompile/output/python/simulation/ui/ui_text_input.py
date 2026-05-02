# Decompiled with unpyc3
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedStringFactoryVariant
from sims4.tuning.tunable import TunableTuple, OptionalTunable, TunableRange, Tunable, AutoFactoryInit, HasTunableSingletonFactory, TunableVariant
from sims.sim_spawner_enums import SimNameType

class _TextInputLengthFixed(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'min_length': OptionalTunable(description="""
             If enabled, specify the minimum length of input text the player has
             to enter before he/she can hit the 'OK' button.
             """, tunable=TunableTuple(length=TunableRange(description="""
                     Minimum amount of characters the user must enter in to the
                     text box before he/she can click on the OK button.
                     """, tunable_type=int, minimum=1, default=1), tooltip=OptionalTunable(description="""
                     If enabled, allows specification of a tooltip to display if
                     the user has entered text length less than min_length.
                     """, tunable=TunableLocalizedStringFactory()))), 'max_length': Tunable(description="""
             Max amount of characters the user can enter into the text box.
             """, tunable_type=int, default=20)}

    def build_msg(self, dialog, msg, *additional_tokens):
        msg.max_length = self.max_length
        if self.min_length is not None:
            msg.min_length = self.min_length.length
            if self.min_length.tooltip is not None:
                msg.input_too_short_tooltip = dialog._build_localized_string_msg(self.min_length.tooltip, *additional_tokens)

class _TextInputLengthName(HasTunableSingletonFactory, AutoFactoryInit):
    min_length = 0

    def build_msg(self, dialog, msg, *additional_tokens):
        msg.max_length = 14

class _TextInputLengthNameFirst(_TextInputLengthName):

    def build_msg(self, dialog, msg, *additional_tokens):
        super().build_msg(dialog, msg, *additional_tokens)
        msg.min_length = 1

class _TextInputLengthNameLast(_TextInputLengthName):

    def build_msg(self, dialog, msg, *additional_tokens):
        super().build_msg(dialog, msg, *additional_tokens)
        sim_info = dialog.get_text_input_reference_sim()
        from sims.sim_spawner import SimSpawner
        if sim_info.extended_species in SimSpawner.SPECIES_TO_NAME_TYPE:
            name_type = SimSpawner.SPECIES_TO_NAME_TYPE[sim_info.extended_species]
        else:
            name_type = SimNameType.DEFAULT
        if name_type in SimSpawner.NAME_TYPES_WITH_OPTIONAL_NAMES:
            msg.min_length = 0
        else:
            msg.min_length = 1

class _TunableTextInputLengthVariant(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, fixed=_TextInputLengthFixed.TunableFactory(), cas_first_name=_TextInputLengthNameFirst.TunableFactory(), cas_last_name=_TextInputLengthNameLast.TunableFactory(), default='fixed', **kwargs)

class UiTextInput(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'default_text': OptionalTunable(description="""
            Default text that will show up when the text box is not in focus if
            the user hasn't entered anything in the text box yet.
            
            If only default text is set, the text box will be blank when the
            user puts it in focus.
            """, tunable=TunableLocalizedStringFactory()), 'initial_value': OptionalTunable(description="""
            The initial value of the text in the textbox. This is different from
            default text because the initial value stays regardless of if the
            text box is in focus.
            """, tunable=TunableLocalizedStringFactoryVariant()), 'title': OptionalTunable(description="""
             Text that will be shown with the text input to describe what that
             user is inputing.
             """, tunable=TunableLocalizedStringFactory()), 'length_restriction': _TunableTextInputLengthVariant(), 'restricted_characters': OptionalTunable(description="""
             A string containing the character set regex to determine restricted
             characters in the text input.
             """, tunable=TunableLocalizedStringFactory()), 'check_profanity': Tunable(description="""
            If enabled, we will check the input text for profanity.
            """, tunable_type=bool, default=False), 'height': OptionalTunable(description="""
            If enabled allows you to specify the height of the text input in the UI. The height is the number of pixels
            added to the height of a single line of text in the UI.
            
            If disabled then the height will be set to -1 which means that no height has been specified and it will use 
            whatever the default behavior is.
            """, tunable=TunableRange(description="""
                The desired height of the text input.
                """, tunable_type=int, minimum=0, default=0))}

    def __init__(self, *args, sort_order, **kwargs):
        super().__init__(*args, **kwargs)
        self.sort_order = sort_order

    @property
    def min_length(self):
        return self.length_restriction.min_length

    def build_msg(self, dialog, msg, name, text_input_overrides=None, additional_tokens=(), max_value=None, invalid_max_tooltip=None, min_value=None, invalid_min_tooltip=None):
        initial_value = self.initial_value
        if text_input_overrides is not None:
            if name not in text_input_overrides:
                return
            initial_value = text_input_overrides[name] or self.initial_value
        text_input_msg = msg.text_input.add()
        text_input_msg.text_input_name = name
        if initial_value is not None:
            text_input_msg.initial_value = dialog._build_localized_string_msg(initial_value, *additional_tokens)
        if self.default_text is not None:
            text_input_msg.default_text = dialog._build_localized_string_msg(self.default_text, *additional_tokens)
        if self.title:
            text_input_msg.title = dialog._build_localized_string_msg(self.title, *additional_tokens)
        if self.restricted_characters is not None:
            text_input_msg.restricted_characters = dialog._build_localized_string_msg(self.restricted_characters, *additional_tokens)
        if max_value is not None:
            text_input_msg.max_value = int(max_value)
        if invalid_max_tooltip is not None:
            text_input_msg.input_invalid_max_tooltip = dialog._build_localized_string_msg(invalid_max_tooltip, *additional_tokens)
        if min_value is not None:
            text_input_msg.min_value = int(min_value)
        if invalid_min_tooltip is not None:
            text_input_msg.input_invalid_min_tooltip = dialog._build_localized_string_msg(invalid_min_tooltip, *additional_tokens)
        text_input_msg.check_profanity = self.check_profanity
        self.length_restriction.build_msg(dialog, text_input_msg, *additional_tokens)
        text_input_msg.height = self.height if self.height is not None else -1

