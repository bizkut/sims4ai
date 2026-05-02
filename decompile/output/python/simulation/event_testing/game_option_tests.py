# Decompiled with unpyc3
import enum
import services
from autonomy.settings import NPCAutonomyType
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from event_testing.test_events import TestEvent
from sims4.collections import frozendict
from sims4.common import Pack, is_available_pack
from sims4.tuning.tunable import TunableEnumEntry, HasTunableSingletonFactory, AutoFactoryInit, Tunable

class TestableGameOptions(enum.IntFlags):
    CIVIC_POLICY_NPC_VOTING_ENABLED = ...
    ECO_FOOTPRINT_GAMEPLAY = ...
    DUST_SYSTEM_ENABLED = ...
    RESTRICT_NPC_WEREWOLVES = ...
    DISABLE_LUNAR_EFFECTS = ...
    SELF_DISCOVERY_ENABLED = ...
    CAREER_LAY_OFF_ENABLED = ...
    NPC_AUTONOMY_FRIENDLY = ...
    NPC_AUTONOMY_ROMANTIC = ...
    NPC_AUTONOMY_BREAKUPS = ...
    HEIRLOOM_OBJECTS_ENABLED = ...
    ANIMAL_AGING_ENABLED = ...
    BURGLAR_ENABLED = ...
    RESTRICT_NPC_FAIRIES = ...
    BALANCE_SYSTEM_ENABLED = ...
    LUCK_ENABLED = ...
    AILMENTS_ENABLED = ...
    RENTAL_UNIT_EVENTS_ENABLED = ...
    NPC_BLACKMAIL_SYSTEM_ENABLED = ...
    SCANDAL_SYSTEM_ENABLED = ...
    DYNASTY_PRESTIGE_DECAY_ENABLED = ...
    REQUIRED_PACK_BY_OPTION = frozendict({CIVIC_POLICY_NPC_VOTING_ENABLED: Pack.EP09, ECO_FOOTPRINT_GAMEPLAY: Pack.EP09, DUST_SYSTEM_ENABLED: Pack.SP22, RESTRICT_NPC_WEREWOLVES: Pack.GP12, SELF_DISCOVERY_ENABLED: Pack.EP13, CAREER_LAY_OFF_ENABLED: Pack.EP13, RENTAL_UNIT_EVENTS_ENABLED: Pack.EP15, HEIRLOOM_OBJECTS_ENABLED: Pack.EP17, RESTRICT_NPC_FAIRIES: Pack.EP19, BALANCE_SYSTEM_ENABLED: Pack.EP19, LUCK_ENABLED: Pack.EP19, AILMENTS_ENABLED: Pack.EP19, NPC_BLACKMAIL_SYSTEM_ENABLED: Pack.EP21, SCANDAL_SYSTEM_ENABLED: Pack.EP21, DYNASTY_PRESTIGE_DECAY_ENABLED: Pack.EP21})

    @property
    def supporting_pack_installed(self):
        pack = TestableGameOptions.REQUIRED_PACK_BY_OPTION.get(self, None)
        return pack is None or is_available_pack(pack)

class SimInfoGameplayOptionsTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'gameplay_option': TunableEnumEntry(description="""
            The gameplay option to test. This test will pass if this option is
            set.
            """, tunable_type=TestableGameOptions, default=TestableGameOptions.CIVIC_POLICY_NPC_VOTING_ENABLED), 'invert': Tunable(description="""
            If enabled, requires the option to be unset for the test to pass.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {}

    def get_test_events_to_register(self):
        return (TestEvent.TestedGameOptionChanged,)

    def get_custom_event_registration_keys(self):
        return ((TestEvent.TestedGameOptionChanged, self.gameplay_option),)

    def __call__(self, test_targets=None):
        if not self.gameplay_option.supporting_pack_installed:
            return TestResult(False, '{} option missing required pack', self.gameplay_option, self.tooltip)
        value = None
        if self.gameplay_option == TestableGameOptions.CIVIC_POLICY_NPC_VOTING_ENABLED or self.gameplay_option == TestableGameOptions.ECO_FOOTPRINT_GAMEPLAY:
            street_service = services.street_service()
            if street_service is not None:
                if self.gameplay_option == TestableGameOptions.CIVIC_POLICY_NPC_VOTING_ENABLED:
                    value = street_service.enable_automatic_voting
                else:
                    value = street_service.enable_eco_footprint
        elif self.gameplay_option == TestableGameOptions.DUST_SYSTEM_ENABLED:
            dust_service = services.dust_service()
            if dust_service is not None:
                value = dust_service.game_option_enabled
        elif self.gameplay_option == TestableGameOptions.RESTRICT_NPC_WEREWOLVES:
            misc_option_service = services.misc_options_service()
            if misc_option_service is not None:
                value = misc_option_service.restrict_npc_werewolves
        elif self.gameplay_option == TestableGameOptions.RESTRICT_NPC_FAIRIES:
            misc_option_service = services.misc_options_service()
            if misc_option_service is not None:
                value = misc_option_service.restrict_npc_fairies
        elif self.gameplay_option == TestableGameOptions.DISABLE_LUNAR_EFFECTS:
            lunar_cycle_service = services.lunar_cycle_service()
            value = lunar_cycle_service.lunar_effects_disabled
        elif self.gameplay_option == TestableGameOptions.SELF_DISCOVERY_ENABLED:
            misc_option_service = services.misc_options_service()
            if misc_option_service is not None:
                value = misc_option_service.self_discovery_enabled
        elif self.gameplay_option == TestableGameOptions.CAREER_LAY_OFF_ENABLED:
            career_service = services.get_career_service()
            if career_service is not None:
                value = career_service.career_lay_off_enabled
        elif self.gameplay_option == TestableGameOptions.NPC_AUTONOMY_FRIENDLY:
            autonomy_service = services.autonomy_service()
            if autonomy_service is not None:
                value = autonomy_service.global_autonomy_settings.get_npc_setting(NPCAutonomyType.FRIENDLY)
        elif self.gameplay_option == TestableGameOptions.NPC_AUTONOMY_ROMANTIC:
            autonomy_service = services.autonomy_service()
            if autonomy_service is not None:
                value = autonomy_service.global_autonomy_settings.get_npc_setting(NPCAutonomyType.ROMANTIC)
        elif self.gameplay_option == TestableGameOptions.ANIMAL_AGING_ENABLED:
            animal_service = services.animal_service()
            if animal_service is not None:
                value = animal_service.creature_aging_enabled
        elif self.gameplay_option == TestableGameOptions.NPC_AUTONOMY_BREAKUPS:
            autonomy_service = services.autonomy_service()
            if autonomy_service is not None:
                value = autonomy_service.global_autonomy_settings.get_npc_setting(NPCAutonomyType.BREAKUPS)
        elif self.gameplay_option == TestableGameOptions.HEIRLOOM_OBJECTS_ENABLED:
            misc_option_service = services.misc_options_service()
            if misc_option_service is not None:
                value = misc_option_service.heirloom_objects_enabled
        elif self.gameplay_option == TestableGameOptions.BURGLAR_ENABLED:
            misc_option_service = services.misc_options_service()
            if misc_option_service is not None:
                value = misc_option_service._burglar_enabled
        elif self.gameplay_option == TestableGameOptions.BALANCE_SYSTEM_ENABLED:
            misc_option_service = services.misc_options_service()
            if misc_option_service is not None:
                value = misc_option_service.balance_system_enabled
        elif self.gameplay_option == TestableGameOptions.LUCK_ENABLED:
            luck_service = services.get_luck_service()
            if luck_service is not None:
                value = luck_service.luck_enabled
        elif self.gameplay_option == TestableGameOptions.AILMENTS_ENABLED:
            misc_option_service = services.misc_options_service()
            if misc_option_service is not None:
                value = misc_option_service.ailments_enabled
        elif self.gameplay_option == TestableGameOptions.RENTAL_UNIT_EVENTS_ENABLED:
            multi_unit_event_service = services.multi_unit_event_service()
            if multi_unit_event_service is not None:
                value = multi_unit_event_service.events_enabled
        elif self.gameplay_option == TestableGameOptions.NPC_BLACKMAIL_SYSTEM_ENABLED:
            scandal_service = services.sim_secrets_service()
            if scandal_service is not None:
                value = scandal_service.npc_blackmail_system_enabled
        elif self.gameplay_option == TestableGameOptions.SCANDAL_SYSTEM_ENABLED:
            scandal_service = services.sim_secrets_service()
            if scandal_service is not None:
                value = scandal_service.scandal_system_enabled
        elif self.gameplay_option == TestableGameOptions.DYNASTY_PRESTIGE_DECAY_ENABLED:
            dynasty_service = services.dynasty_service()
            if dynasty_service is not None:
                value = dynasty_service.dynasty_prestige_decay_enabled
        if value is None:
            return TestResult(False, 'game option {} is unknown in current pack', self.gameplay_option, tooltip=self.tooltip)
        if self.invert:
            if value:
                return TestResult(False, 'test negated, game option {} is set to {}', self.gameplay_option, value, tooltip=self.tooltip)
        elif not value:
            return TestResult(False, 'game option {} is set to {}', self.gameplay_option, value, tooltip=self.tooltip)
        return TestResult.TRUE

