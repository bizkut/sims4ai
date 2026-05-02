# Decompiled with unpyc3
from interactions import ParticipantTypeSingleSim
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableEnumEntry, TunableReference, Tunable, TunableResourceKey, TunableColor, OptionalTunable
from sims4.tuning.tunable_base import ExportModes
import services
import sims4.log
from sims4.tuning.tunable_hash import TunableStringHash64
logger = sims4.log.Logger('Ensembles', default_owner='jjacobson')

class AddToEnsemble(XevtTriggeredElement):
    FACTORY_TUNABLES = {'actor': TunableEnumEntry(description="""
            The Sim who will be inviting the target to the ensemble.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'target': TunableEnumEntry(description="""
            The Sim who will be put into the ensemble with the actor.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.TargetSim), 'ensemble_type': TunableReference(description="""
            The type of ensemble to put these Sims into.
            """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE))}

    def _do_behavior(self, *args, **kwargs):
        actor = self.interaction.get_participant(self.actor)
        if actor is None:
            logger.error("AddToEnsemble: Trying to add actor Sim who doesn't exist.")
            return
        target = self.interaction.get_participant(self.target)
        if target is None:
            logger.error("AddToEnsemble: Trying to add target Sim who doesn't exist.")
            return
        services.ensemble_service().create_ensemble(self.ensemble_type, (actor, target))

class RemoveFromEnsemble(XevtTriggeredElement):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The Sim that will be removed from an ensemble.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'ensemble_type': TunableReference(description="""
            The type of ensemble to remove these Sims from.
            """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE))}

    def _do_behavior(self, *args, **kwargs):
        subject = self.interaction.get_participant(self.subject)
        if subject is None:
            logger.error('RemoveFromEnsemble: Trying to remove a non-existent Sim from an ensemble.')
            return
        services.ensemble_service().remove_sim_from_ensemble(self.ensemble_type, subject)

class DestroyEnsemble(XevtTriggeredElement):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The Sim who's ensemble will be destroyed.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'ensemble_type': TunableReference(description="""
            The type of ensemble to destroy.
            """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE))}

    def _do_behavior(self, *args, **kwargs):
        subject = self.interaction.get_participant(self.subject)
        if subject is None:
            logger.error("DestroyEnsemble: Trying to destroy a non-existent Sim's ensemble.")
            return
        services.ensemble_service().destroy_sims_ensemble(self.ensemble_type, subject)

class UpdateEnsemblePlumbbobTexture(BaseLootOperation):
    FACTORY_TUNABLES = {'ensemble_type': TunableReference(description="""
            The type of ensemble we want to update the texture
            Sim should be part of the ensemble to affect it
            """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE)), 'icon': OptionalTunable(description="""
            If enabled, this will override the plumbbob ensemble texture
            If not, it will clear any existing texture
            """, tunable=TunableStringHash64(description="""
                The texture that will be on the ensemble plumbbob
                """, default='', allow_empty=True, export_modes=ExportModes.ClientBinary, export_to_binary=True))}

    def __init__(self, ensemble_type, icon, **kwargs):
        super().__init__(**kwargs)
        self._ensemble_type = ensemble_type
        self._icon = icon

    def _apply_to_subject_and_target(self, subject, target, resolver):
        subject_sim = subject.get_sim_instance()
        if subject_sim is None:
            return
        ensemble = services.ensemble_service().get_ensemble_for_sim(self._ensemble_type, subject_sim)
        if ensemble is not None:
            icon_id = 0
            if self._icon is not None:
                icon_id = self._icon
            ensemble.override_texture(icon_id)

class UpdateEnsemblePlumbbobTint(BaseLootOperation):
    FACTORY_TUNABLES = {'ensemble_type': TunableReference(description="""
            The type of ensemble we want to update the tint.
            Sim must be part of this ensemble to take effect 
            """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE)), 'color': TunableColor.TunableColorRGBA(description="""
            Color of the new Tint
            """), 'clear_color': Tunable(description="""
            Clear any color that has been applied before
            """, tunable_type=bool, default=False)}

    def __init__(self, ensemble_type, color, clear_color, **kwargs):
        super().__init__(**kwargs)
        self._ensemble_type = ensemble_type
        self._color = color
        self._clear_color = clear_color

    def _apply_to_subject_and_target(self, subject, target, resolver):
        subject_sim = subject.get_sim_instance()
        if subject_sim is None:
            return
        ensemble = services.ensemble_service().get_ensemble_for_sim(self._ensemble_type, subject_sim)
        if ensemble is not None:
            (r, g, b, a) = sims4.color.to_rgba(self._color)
            alpha = 0 if self._clear_color else a
            ensemble.override_tint(self._color, alpha)

class RemoveFromEnsembleLoot(BaseLootOperation):
    FACTORY_TUNABLES = {'ensemble_type': TunableReference(description="""
            The type of ensemble to remove these Sims from.
            """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE))}

    def __init__(self, subject, ensemble_type, **kwargs):
        super().__init__(**kwargs)
        self._ensemble_type = ensemble_type
        self._subject = subject

    def _apply_to_subject_and_target(self, subject, target, resolver):
        subject_sim = subject.get_sim_instance()
        if subject_sim is None:
            logger.error('RemoveFromEnsembleLoot: Trying to remove a non-existent Sim from an ensemble.')
            return
        services.ensemble_service().remove_sim_from_ensemble(self._ensemble_type, subject_sim)

