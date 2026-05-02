# Decompiled with unpyc3
from sims4.localization import TunableLocalizedStringFactoryVariant, LocalizationHelperTuning
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, OptionalTunable, TunableTuple
from singletons import DEFAULT
import sims4.log
logger = sims4.log.Logger('Localization', default_owner='epanero')

class LocalizedStringHouseholdNameSelector(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'empty_household': OptionalTunable(description="""
            When enabled, this string will be used if the provided household
            does not have any members.
            """, tunable=TunableLocalizedStringFactoryVariant(description="""
                The string to use if the provided household has no members. This
                string is provided the same tokens as the original string.
                """)), 'single_sim': OptionalTunable(description="""
            When enabled, this string will be used if the Sim is the only member
            of the household. If disabled, this check will be ignored.
            """, tunable=TunableLocalizedStringFactoryVariant(description="""
                The string to use if the Sim is the only member of the
                household. The first token is the only Sim of the household. It
                might differ from the original Sim if the provided household is
                different. The original Sim is the last token.
                """)), 'single_family': OptionalTunable(description="""
            When enabled, this string will be used if the Sim is part of a
            household where all Sims share the same last name. If disabled, this
            check will be ignored.
            """, tunable=TunableLocalizedStringFactoryVariant(description="""
                The string to use if all Sims in the household share the same
                last name. The first token is a string containing the household
                name. The original Sim is the last token.
                """)), 'fallback': TunableLocalizedStringFactoryVariant(description="""
            The string to use of no other rule applies. The first token is a
            string containing the household name.
            """), 'pets': OptionalTunable(description="""
            If enabled, pet specific text is appended to the string.
            """, tunable=TunableTuple(description="""
                The various strings that apply specifically to pets.
                """, single_pet=TunableLocalizedStringFactoryVariant(description="""
                    The string to use if there is only one pet in the household.
                    The first token is the pet.
                    """), multiple_pets=TunableLocalizedStringFactoryVariant(description="""
                    The string to use if there is more than one pet in the
                    household. The first token is the list of pets.
                    """)))}

    def _get_string_for_humans(self, sim, household, *args, **kwargs):
        humans = tuple(household.get_humans_gen()) if household is not None else ()
        if self.empty_household is not None and not (household is None or not humans):
            return self.empty_household(sim, *args, **kwargs)
        if household is None:
            logger.error("LocalizedStringHouseholdNameSelector is being provided a None household, but 'empty_household' text is unset.")
            return LocalizationHelperTuning.get_raw_text('')
        if self.single_sim is not None and len(humans) == 1:
            return self.single_sim(humans[0], *args + (sim,), **kwargs)
        if self.single_family is not None and all(sim_info.last_name == sim.last_name for sim_info in humans) and sim.last_name == household.name:
            return self.single_family(sim.last_name, *args + (sim,), **kwargs)
        return self.fallback(household.name, *args + (sim,), **kwargs)

    def _get_string_for_pets(self, sim, household, *args, **kwargs):
        if self.pets is None:
            return
        pets = tuple(household.get_pets_gen()) if household is not None else ()
        if len(pets) == 1:
            return self.pets.single_pet(pets[0], *args, **kwargs)
        elif pets:
            return self.pets.multiple_pets(pets, *args, **kwargs)

    def __call__(self, sim, *args, household=DEFAULT, **kwargs):
        household = sim.household if household is DEFAULT else household
        string = self._get_string_for_humans(sim, household, *args, **kwargs)
        pets_string = self._get_string_for_pets(sim, household, *args, **kwargs)
        if pets_string is not None:
            string = LocalizationHelperTuning.NEW_LINE_LIST_STRUCTURE(string, pets_string)
        return string

