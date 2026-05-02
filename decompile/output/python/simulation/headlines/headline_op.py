# Decompiled with unpyc3
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableReference, TunableSet, Tunable, TunableVariant, TunableTuple, OptionalTunable, TunablePackSafeReference
import services
import sims4.resources
import telemetry_helper
logger = sims4.log.Logger('HeadlineOp', default_owner='yozhang')
TELEMETRY_GROUP_HEADLINES = 'HDLN'
TELEMETRY_FIELD_HEADLINE = 'hdln'
TELEMETRY_FIELD_AMOUNT = 'amnt'
TELEMETRY_FIELD_LTUN = 'ltun'
headline_telemetry_writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_HEADLINES)

class HeadlineOp(BaseLootOperation):
    FACTORY_TUNABLES = {'headline': TunableReference(description="""
            The headline that we want to send down when this loot is applied.
            """, manager=services.get_instance_manager(sims4.resources.Types.HEADLINE)), 'amount': Tunable(description="""
            The amount we want to apply to the headline message. Value applied here has no gameplay impact.
            """, tunable_type=float, default=0.0), 'telemetry_headline_info': TunableTuple(send_telemetry_event=Tunable(description="""
                If True, send a telemetry message when this loot is run.
                """, tunable_type=bool, default=False), linked_tuning_instance=OptionalTunable(description="""
                If enabled, send the tuning instance id of the linked tuning
                as an extra field with the headline telemetry message.
                """, tunable=TunableVariant(description="""
                    The tuning instance associated with this headline.
                    """, preference_instance=TunablePackSafeReference(description="""
                        The preference associated with this headline.
                        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions='Preference'))))}

    def __init__(self, *args, headline, amount, telemetry_headline_info, **kwargs):
        super().__init__(*args, **kwargs)
        self.headline = headline
        self.amount = amount
        self.telemetry_headline_info = telemetry_headline_info

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if not subject.is_sim:
            logger.error('Attempting to play a headline on subject: {}, that is not a Sim. Loot: {}', self.subject, self)
            return
        self.headline.send_headline_message(subject.sim_info, self.amount)
        if self.telemetry_headline_info.send_telemetry_event:
            with telemetry_helper.begin_hook(headline_telemetry_writer, TELEMETRY_GROUP_HEADLINES, sim_info=subject.sim_info) as hook:
                hook.write_guid(TELEMETRY_FIELD_HEADLINE, self.headline.guid64)
                hook.write_int(TELEMETRY_FIELD_AMOUNT, self.amount)
                if self.telemetry_headline_info.linked_tuning_instance is not None:
                    hook.write_guid(TELEMETRY_FIELD_LTUN, self.telemetry_headline_info.linked_tuning_instance.guid64)

