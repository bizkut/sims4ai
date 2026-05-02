# Decompiled with unpyc3
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableMapping, TunableEnumEntry, TunableTuple, TunableRange, TunableReference, Tunable
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType
import sims4.resources
from interactions.utils.death_enums import DeathType
from interactions.utils.tunable_icon import TunableIcon
from sims.aging.aging_transition import TunableAgingTransitionReference
from sims.sim_info_types import Age
import services
logger = sims4.log.Logger('AgingData')

class AgingData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'ages': TunableMapping(description="""
            All available ages for this Sim, and any data associated with that
            specific age.
            """, key_type=TunableEnumEntry(description="""
                The available age for the Sim.
                """, tunable_type=Age, default=Age.ADULT, binary_type=EnumBinaryExportType.EnumUint32), value_type=TunableTuple(description="""
                Any further data associated with this age.
                """, transition=TunableAgingTransitionReference(description="""
                    The transition data associated with this age, such as
                    dialogs, notifications, durations, etc...
                    """, pack_safe=True), personality_trait_count=TunableRange(description="""
                    The number of traits available to a Sim of this age.
                    """, tunable_type=int, default=3, minimum=0, export_modes=ExportModes.All), discoverable_personality_trait_count=TunableRange(description="""
                    The number of discoverable traits available to a Sim.
                    """, tunable_type=int, default=0, minimum=0, export_modes=ExportModes.All), cas_icon=TunableIcon(description="""
                    Icon to be displayed in the ui for the age.
                    """, export_modes=ExportModes.ClientBinary), cas_icon_selected=TunableIcon(description="""
                    Icon to be displayed in the UI for the age when buttons are
                    selected.
                    """, export_modes=ExportModes.ClientBinary), cas_name=TunableLocalizedStringFactory(description="""
                    The name to be displayed in the UI for the age.
                    """, export_modes=ExportModes.ClientBinary), cas_name_gender_neutral=TunableLocalizedStringFactory(description="""
                    The gender neutral name to be displayed in the UI for the age.
                    """, export_modes=ExportModes.ClientBinary), export_class_name='AvailableAgeDataTuple'), minlength=1, tuple_name='AvailableAgeDataMapping'), 'age_up_interaction': TunableReference(description="""
            The default interaction that ages Sims up. This is called when Sims
            auto-age or when the \"Age Up\" cheat is invoked.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), 'old_age_interaction': TunableReference(description="""
            The default interaction that transitions a Sim from old age to
            death.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), 'old_age_npc_death_type_fallback': TunableEnumEntry(description="""
            Used if the Old Age Interaction is not a death interaction.  In that
            case, the non-instanced NPCs are not running the interaction but also
            can't get their death type from the interaction's tuning.  This value
            is used as a fallback.  The NPC's death type set to this value, and 
            it will effectively become a ghost.
            """, tunable_type=DeathType, default=DeathType.NONE, pack_safe=True), 'bonus_days': TunableMapping(description="""
            Specify how much bonus time is added to elder Sims
            possessing these traits.
            """, key_type=TunableReference(description="""
                The trait associated with this modifier.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), value_type=Tunable(description="""
                The modifier associated with this trait.
                """, tunable_type=float, default=0))}

    def get_age_transition_data(self, age):
        return self.ages[age].transition

    def get_birth_age(self):
        return min(self.ages)

    def get_lifetime_duration(self, sim_info):
        return sum(age_data.transition.get_age_duration(sim_info) for age_data in self.ages.values())

    def get_lifetime_bonus(self, sim_info):
        lifetime_duration = self.get_lifetime_duration(sim_info)
        bonus_multiplier = sum(modifier for (trait, modifier) in self.bonus_days.items() if sim_info.has_trait(trait))
        return lifetime_duration*bonus_multiplier

    def get_cas_personality_trait_count(self, age):
        age_data = self.ages.get(age, None)
        if age_data is None:
            raise ValueError('{} is not in {}'.format(age, self.ages))
        return age_data.personality_trait_count

    def get_discoverable_personality_trait_count(self, age):
        age_data = self.ages.get(age, None)
        if age_data is None:
            raise ValueError('{} is not in {}'.format(age, self.ages))
        return age_data.discoverable_personality_trait_count

    def get_next_age(self, age):
        ages = tuple(sorted(self.ages))
        for (current_age, next_age) in zip(ages, ages[1:]):
            if current_age <= age < next_age:
                return next_age
        raise ValueError('There is no age after {}'.format(age))

    def get_previous_age(self, age):
        ages = tuple(sorted(self.ages))
        for (previous_age, current_age) in zip(ages, ages[1:]):
            if previous_age < age <= current_age:
                return previous_age

