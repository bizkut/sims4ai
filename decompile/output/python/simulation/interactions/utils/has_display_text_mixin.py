# Decompiled with unpyc3
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableVariant

class HasDisplayTextMixin:
    TEXT_USE_DEFAULT = 0
    TEXT_NONE = 1
    FACTORY_TUNABLES = {'text': TunableVariant(description="""
            Specify the display text to use for this tunable. This tuning
            structure may be shared across multiple tunables. It is up to the
            system consuming the tunable to determine in which ways the tuned
            display text is used.
            
            e.g. Loot Operations
             The adventure system auto-generates notifications based on the loot
             that was awarded from a chance card. A loot's display text, if
             used, will be an item in the generated bulleted list. The ability
             to override display text allows tuners to set custom next in such
             notifications.
             
            e.g. Reward Tuning
             Rewards have display text so that, similarly to adventures, a
             bulleted list of entries can be auto-generated when obtained by a
             Sim. Use this tunable to control the text of such entries.
            """, override=TunableLocalizedStringFactory(description="""
                Specify a string override. The tokens are different depending on
                the type of tunable.
                """), locked_args={'use_default': TEXT_USE_DEFAULT, 'no_text': TEXT_NONE}, default='use_default')}

    def __init__(self, *args, text=None, **kwargs):
        super().__init__(*args, **kwargs)
        if text is None and hasattr(self, 'text'):
            self.__display_text = self.text
        else:
            self.__display_text = text

    def get_display_text(self, resolver=None):
        if self.__display_text == self.TEXT_USE_DEFAULT:
            return self._get_display_text(resolver=resolver)
        if self.__display_text == self.TEXT_NONE:
            return
        return self.__display_text(*self._get_display_text_tokens(resolver=resolver))

    def _get_display_text(self, resolver=None):
        pass

    def _get_display_text_tokens(self, resolver=None):
        return ()

