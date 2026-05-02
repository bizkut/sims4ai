# Decompiled with unpyc3
from __future__ import annotations
import date_and_time
import services
import sims4.resources
from buffs.tunable import TunablePackSafeBuffReference
from interactions.utils.display_mixin import get_display_mixin
from interactions.utils.localization_tokens import LocalizationTokens
from sims.secrets.sim_secret_enums import SecretSeverity, SecretStatus, RelationshipSecretStatus
from sims.secrets.sim_secret_tunables import SimSecretTunables
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedStringFactoryVariant
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableList, TunableReference, Tunable, TunableTuple, OptionalTunable, TunableEnumEntry, TunablePackSafeReference, TunableThreshold
from sims4.tuning.tunable_base import ExportModes, GroupNames
from tunable_multiplier import TunableMultiplier
from tunable_time import TunableTimeSpan
import id_generator
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import Set
logger = sims4.log.Logger('Sim Secrets', default_owner='cparrish')
TunableSimSecretDisplayMixin = get_display_mixin(has_icon=True, has_tooltip=True, use_string_tokens=True, export_modes=ExportModes.All)

class SimSecret(TunableSimSecretDisplayMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET)):
    INSTANCE_TUNABLES = {'weight': TunableMultiplier.TunableFactory(description="""
            The weight of this secret being chosen based on tuned tests.
            """), 'secret_status': TunableEnumEntry(description="""
            The status of the secret to indicate if it is still an undiscovered secret, if it has been revealed, buried 
            """, tunable_type=SecretStatus, default=SecretStatus.SECRET), 'secret_expiration_time': TunableTimeSpan(description="""
            The number of hours the secret expiration alarm run for.
            """, default_hours=22), 'secret_severity': TunableEnumEntry(description="""
            The severity of the secret that will determine the impact of the scandal effects when the secret is revealed.
            """, tunable_type=SecretSeverity, default=SecretSeverity.MINOR), 'secret_costs': TunableTuple(info_broker_buy_cost=Tunable(description="""
                The secret's price when it is purchased from the information broker.
                """, tunable_type=int, default=1), info_broker_sell_cost=Tunable(description="""
                The amount of simoleons that the sim gets when selling this secret to the information broker.
                """, tunable_type=int, default=1), info_broker_bury_cost=Tunable(description="""
                The amount of simoleons that will take the information broker to bury the secret.
                """, tunable_type=int, default=1), blackmail_extortion_amount=Tunable(description="""
                The sum of money that will be requested if someone attempts to blackmail using this secret.
                """, tunable_type=int, default=1)), 'loot_on_discovery': TunableList(description="""
            A list of loot operations that will be applied to the discoverer sim when they discover a secret.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_discovery_owner_discoverer': TunableList(description="""
            A list of loot operations that will be applied to both the secret owner and the discoverer sim when the 
            secret is discovered.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_discovery_complicit_discoverer': TunableList(description="""
            A list of loot operations that will be applied to the complicit sim and the discoverer sim when the secret 
            is discovered.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'scandal_effects': OptionalTunable(description="""
            The loots and buffs that will be applied when the scandal starts and ends.
            """, tunable=TunableTuple(scandal_commodity=OptionalTunable(description="""
                    If enabled, it will be added a commodity for the scandals.
                    """, tunable=TunableTuple(commodity=TunablePackSafeReference(description="""
                            The commodity representing this scandal. It will be used to manage the time a scandal remains active
                            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',)), scandal_threshold=TunableThreshold(description="""
                            The threshold that we are trying to reach.
                            """))), loot_on_start=TunableList(description="""
                    A list of loot operations that will be applied when the scandal starts.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), loot_on_end=TunableList(description="""
                    A list of loot operations that will be applied when the scandal ends.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), loot_on_all_complicit_sims=TunableList(description="""
                    A list of loot operations that will be applied to both complicit sims.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), scandal_buffs=TunableList(description="""
                    A list of buffs that will be applied when a secret is revealed.
                    """, tunable=TunablePackSafeBuffReference(description="""
                    A buff to be added to the Sim.
                    """)), scandal_effects_description=OptionalTunable(description="""
                    The description of the scandal effects that will be displayed in the Notebook.
                    """, tunable=TunableLocalizedStringFactory()))), 'creating_secret_warning_text': TunableLocalizedStringFactoryVariant(description="""
            If tuned, this text will display below the Accept button in the modal asking if you want to create this secret.

            Span tags can be used to change the color of the text to green/positive and red/negative.
            <span class=\"positive\">TEXT</span> will make the word TEXT green
            <span class=\"negative\">TEXT</span> will make the word TEXT red
            """, allow_none=True, tuning_group=GroupNames.UI), 'text_tokens': LocalizationTokens.TunableFactory(description="""
            Localization tokens to be passed into the texts for this secret.
            """, tuning_group=GroupNames.UI), 'child_teen_safe': Tunable(description="""
            If True, this secret will only be available for adults to own or discover. 
            """, tunable_type=bool, default=False)}

    def __init__(self, secret_status:'SecretStatus'=None, complicit_sim_ids=None, secret_id=None, initial_status=None, secret_remaining_time=None, sold=False, dead_complicit_sims_ids=None, from_load=False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._created_time = services.time_service().sim_now
        self.secret_id = secret_id if secret_id is not None else id_generator.generate_object_id()
        self.blackmailed = False
        if not from_load:
            self.complicit_sims = set()
            self.dead_complicit_sims = set()
            if complicit_sim_ids is not None:
                for sim_id in complicit_sim_ids:
                    sim_info = services.sim_info_manager().get(sim_id)
                    if sim_info is not None:
                        self.complicit_sims.add(sim_id)
                    else:
                        self.dead_complicit_sims.add(sim_id)
        else:
            self.complicit_sims = complicit_sim_ids
            self.dead_complicit_sims = dead_complicit_sims_ids if dead_complicit_sims_ids is not None else set()
        self.secret_status = secret_status if secret_status is not None else self.secret_status
        self.expired = False
        self.initial_status = initial_status if initial_status is not None else self.secret_status
        self.secret_remaining_time = secret_remaining_time if secret_remaining_time is not None else self.secret_expiration_time().in_seconds()
        self.sold = sold
        self.secret_keepers = {}
        self.notebook_status = {}
        self.scandal_commodity_handler = None

    @classmethod
    def _verify_tuning_callback(cls):
        if not cls._display_data.instance_display_name:
            logger.error("Secrets require a display name, but secret ({})'s display name has a value of None.".format(str(cls)))
        if not cls._display_data.instance_display_tooltip:
            logger.error("Secrets require a display tooltip, but secret ({})'s display tooltip has a value of None.".format(str(cls)))
        if not cls._display_data.instance_display_icon:
            logger.error("Secrets require a display icon, but secret ({})'s display icon has a value of None.".format(str(cls)))

    @property
    def display_name(self):
        return self._display_data.instance_display_name

    @property
    def display_description(self):
        return self._display_data.instance_display_tooltip

    @property
    def display_icon(self):
        return self._display_data.instance_display_icon

    @property
    def original_complicit_sims(self) -> 'Set[int]':
        return self.complicit_sims.union(self.dead_complicit_sims)

    @property
    def remaining_expiration_time(self):
        if self.secret_status == SecretStatus.EXPIRED:
            return 0
        if self.secret_status == SecretStatus.REVEALED:
            if self.scandal_effects is not None:
                sim_info = services.sim_info_manager().get(list(self.complicit_sims)[0])
                commodity_inst = sim_info.commodity_tracker.get_statistic(self.scandal_effects.scandal_commodity.commodity)
                if commodity_inst is not None:
                    decay_time_minutes = commodity_inst.get_decay_time(self.scandal_effects.scandal_commodity.scandal_threshold)
                    if decay_time_minutes is None:
                        return 0
                    decay_time_span = date_and_time.create_time_span(minutes=decay_time_minutes).in_seconds()
                    return int(decay_time_span)
        else:
            lifetime = self.secret_remaining_time - (services.time_service().sim_now - self._created_time).in_seconds()
            return sims4.math.clamp(0, int(lifetime), sims4.math.MAX_UINT64)
        return 0

    @property
    def has_expired(self):
        return self.secret_status == SecretStatus.EXPIRED or (self.remaining_expiration_time <= 0 or self.secret_status == SecretStatus.BURIED)

    @property
    def created_as_scandal(self):
        return self.initial_status == SecretStatus.REVEALED

    @property
    def secret_severity_display_text(self):
        secret_severity_text = SimSecretTunables.SECRET_SEVERITY_DISPLAY_NAME
        if self.secret_severity == SecretSeverity.MINOR:
            return secret_severity_text.severity_minor()
        if self.secret_severity == SecretSeverity.MEDIUM:
            return secret_severity_text.severity_medium()
        elif self.secret_severity == SecretSeverity.MAJOR:
            return secret_severity_text.severity_major()

    @property
    def secret_status_display_text(self):
        secret_picker_status = SimSecretTunables.SECRET_PICKER_STATUS.own_secrets
        if self.sold:
            return secret_picker_status.sold()
        if self.secret_status == SecretStatus.SECRET:
            return secret_picker_status.secret()
        elif self.secret_status == SecretStatus.BURIED:
            return secret_picker_status.buried()

    def is_child_teen_safe(self, sim_info):
        if sim_info is not None and self.child_teen_safe and not sim_info.is_young_adult_or_older:
            return False
        return True

    def relationship_secret_status_display_text(self, secret_owner_id, secret_keeper_id):
        secret_keeper_key = (secret_owner_id, secret_keeper_id) if secret_owner_id < secret_keeper_id else (secret_keeper_id, secret_owner_id)
        if secret_keeper_key in self.secret_keepers:
            secret_relationship_status = self.secret_keepers[secret_keeper_key]
            secret_picker_status = SimSecretTunables.SECRET_PICKER_STATUS.other_sims_secrets
            if secret_relationship_status == RelationshipSecretStatus.DISCOVERED:
                return secret_picker_status.discovered()
            if secret_relationship_status == RelationshipSecretStatus.PROMISED_TO_KEEP:
                return secret_picker_status.confided()
            elif secret_relationship_status in (RelationshipSecretStatus.BLACKMAILED, RelationshipSecretStatus.PRE_BLACKMAILED):
                return secret_picker_status.blackmailed()

