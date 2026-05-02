# Decompiled with unpyc3
import services
import sims4
from event_testing.tests import TunableTestSet
from family_tree.family_tree_service import FamilyTreeService
from sims.fixup.sim_info_fixup_action import _SimInfoFixupAction
from sims4.tuning.tunable import TunableReference, OptionalTunable, TunableList, TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes

class _SimInfoSecretsFixupAction(_SimInfoFixupAction):
    FACTORY_TUNABLES = {'secret': TunableReference(description="""
            Secret to be added to the sim and optionally to complicit sim
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',), pack_safe=True), 'complicit_premade_sim': OptionalTunable(description="""
            When enabled, secret will be added to this sim as well
            """, tunable=TunablePackSafeReference(description="""
                The premade Sim that will be complicit in secret with sim
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE), export_modes=ExportModes.ClientBinary, class_restrictions=('PremadeSimTemplate', 'TunablePremadeAncestor'))), 'discoverer_sims': TunableList(description="""
            List of premade Sims that will be discovering the secret of sim
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE), export_modes=ExportModes.ClientBinary, class_restrictions='PremadeSimTemplate', pack_safe=True)), 'tests': TunableTestSet(description="""
            A set of tests on sim that must pass for this action to be applied.
            """)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def __call__(self, sim_info):
        if self.tests:
            resolver = sim_info.get_resolver()
            if not self.tests.run_tests(resolver):
                return
        sim_secret_service = services.sim_secrets_service()
        if sim_secret_service is None:
            return
        sim_info_manager = services.sim_info_manager()
        ft_service = services.family_tree_service()
        sim_secrets = sim_secret_service.get_sim_secrets_scandals(sim_info.id)
        complicit_sim_id = ft_service.get_sim_id_by_template(self.complicit_premade_sim)

        def is_valid_secret():
            if any(self.secret.guid64 == secret.guid64 for secret in sim_secrets):
                return False
            elif complicit_sim_id:
                complicit_sim_secrets = sim_secret_service.get_sim_secrets_scandals(complicit_sim_id)
                if any(self.secret.guid64 == secret.guid64 for secret in complicit_sim_secrets):
                    return False
            return True

        if is_valid_secret():
            created_secret = sim_secret_service.add_secret_for_sims(sim_id=sim_info.id, secret_guid=self.secret.guid64, secret_status=self.secret.secret_status, complicit_sim_id=complicit_sim_id)
            if self.discoverer_sims and created_secret:
                for premade_discoverer_sim in self.discoverer_sims:
                    discoverer_sim_id = ft_service.get_sim_id_by_template(premade_discoverer_sim)
                    if discoverer_sim_id:
                        sim_secret_service.discover_sim_secret(discoverer_sim=sim_info_manager.get(discoverer_sim_id), secret_owner_id=sim_info.id, existing_secret_id=created_secret.secret_id, show_confirmation_dialog=False)

