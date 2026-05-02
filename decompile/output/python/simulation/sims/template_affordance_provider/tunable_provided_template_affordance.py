# Decompiled with unpyc3
from sims.template_affordance_provider.tunable_affordance_template_discipline import TunableAffordanceTemplateDiscipline
from sims4.tuning.tunable import TunableTuple, TunableSimMinute, TunableList, TunableVariant, OptionalTunable

class TunableProvidedTemplateAffordance(TunableTuple):

    def __init__(self, description="""
        A list of affordances and template data to attach to the affordances and
        then provide on the owning sim for some tunable duration.
        """, **kwargs):
        super().__init__(description=description, post_run_duration=OptionalTunable(description="""
                The amount of time, after the provided (interaction, buff, etc.)
                is done, to provide the templates. If the default time is used,
                the Default Post Run Duration module tuning will be used.
                """, tunable=TunableSimMinute(description="""
                    The amount of time, after the providing interaction ends, this
                    set of template affordances will be provided. A duration of 0
                    minutes means the template affordance will only be provided for
                    the duration of the providing interaction.
                    """, default=0), disabled_name='Use_Default_Time', enabled_name='Use_Custom_Time'), template_affordances=TunableList(description="""
                A list of template affordances and their corresponding template
                data.
                """, tunable=TunableVariant(description="""
                    A template affordance and its template data.
                    """, discipline=TunableAffordanceTemplateDiscipline.TunableFactory(), default='discipline')), **kwargs)

