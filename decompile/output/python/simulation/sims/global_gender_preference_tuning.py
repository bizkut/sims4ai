# Decompiled with unpyc3
import tag
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableReference, TunablePackSafeReference, TunableList, TunableTuple, Tunable, TunableEnumWithFilter
import enum
import services
import sims.sim_info_types
import sims4

class AttractionStatus(enum.Int):
    NOT_ATTRACTED = 0
    ATTRACTED = 1

class ExploringOptionsStatus(enum.Int):
    NOT_EXPLORING = 0
    EXPLORING = 1

class GenderPreferenceType(enum.Int):
    INVALID = 0
    ROMANTIC = 1
    WOOHOO = 2

class GlobalGenderPreferenceTuning:
    GENDER_PREFERENCE = TunableMapping(description="""
        A mapping between gender and the gender preference statistic for easy lookup.
        """, key_type=TunableEnumEntry(description="""
            The gender to index the gender preference to.
            """, tunable_type=sims.sim_info_types.Gender, default=sims.sim_info_types.Gender.MALE), value_type=TunableReference(description="""
            The statistic that represents the matching gender preference.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)))
    GENDER_PREFERENCE_WEIGHTS = TunableMapping(description="""
        A mapping between gender and the weighted random chance of sexual attraction to that gender.
        """, key_type=TunableEnumEntry(description="""
            The gender to index the AttractionStatus list to.
            """, tunable_type=sims.sim_info_types.Gender, default=sims.sim_info_types.Gender.MALE), value_type=TunableList(description="""
            A weightings list for the weighted random choice of sexual attraction.
            """, tunable=TunableTuple(description="""
                A mapping between whether we're attracted to this gender and the desired weight.
                """, attraction_status=TunableEnumEntry(description="""
                Whether the Sim is attracted to this gender or not.
                """, tunable_type=AttractionStatus, default=AttractionStatus.ATTRACTED), weight=Tunable(description="""
                    The weight to denote the percentage of NPCs we want to exist with this sexual attraction.
                    """, tunable_type=int, default=0))))
    GENDER_PREFERENCE_THRESHOLD = Tunable(description="""
        The threshold in which this sim will consider having an appropriate
        gender preference. Note that being GREATER THAN OR EQUAL TO this 
        threshold will indicate the Sim has an attraction to the respective 
        gender and will have the appropriate attraction trait, whereas LESS THAN 
        will indicate the opposite (that they have the NotAttracted trait).
        """, tunable_type=float, default=0)
    ALWAYS_ATTRACTIVE_TRAITS = TunableList(description="""
        Traits corresponding to Sims that are always attractive, e.g. the Grim Reaper.
        """, tunable=TunableReference(description="""
            Any Sim with the specified trait will be always attractive.
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True))
    EXPLORING_SEXUALITY_TRAITS_MAPPING = TunableMapping(description="""
        A mapping between the exploring enum to expected traits for easy lookup.
        """, key_type=TunableEnumEntry(description="""
            Whether Sim should be exploring or not exploring their sexuality.
            """, tunable_type=ExploringOptionsStatus, default=ExploringOptionsStatus.EXPLORING), value_type=TunableReference(description="""
            The matching trait representative of exploring or not exploring sexuality.
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)))
    EXPLORING_SEXUALITY_WEIGHTS = TunableList(description="""
        A weightings list for the weighted random choice of exploring sexuality.
        """, tunable=TunableTuple(exploring_sexuality=TunableEnumEntry(description="""
                Whether Sim should be exploring or not exploring their sexuality.
                """, tunable_type=ExploringOptionsStatus, default=ExploringOptionsStatus.EXPLORING), weight=Tunable(description="""
                The weight to denote the percentage of NPCs we want to exist with this trait.
                """, tunable_type=int, default=0)))
    ROMANTIC_PREFERENCE_TRAITS_MAPPING = TunableMapping(description="""
        A mapping between gender and the romantic orientation traits for easy lookup.
        """, key_type=TunableEnumEntry(description="""
            The gender to index the attraction trait to.
            """, tunable_type=sims.sim_info_types.Gender, default=sims.sim_info_types.Gender.MALE), value_type=TunableTuple(description="""
            A tuple of traits representing that the Sim is attracted and not attracted, respectively.
            """, is_attracted_trait=TunableReference(description="""
                Reference to the trait that denotes that the Sim is attracted to this gender.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)), not_attracted_trait=TunableReference(description="""
                Reference to the trait that denotes that the Sim is not attracted to this gender.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT))))
    WOOHOO_PREFERENCE_TRAITS_MAPPING = TunableMapping(description="""
        A mapping between gender and the woohoo orientation traits for easy lookup.
        """, key_type=TunableEnumEntry(description="""
            The gender to index the attraction trait to.
            """, tunable_type=sims.sim_info_types.Gender, default=sims.sim_info_types.Gender.MALE), value_type=TunableTuple(description="""
            A tuple of traits representing that the Sim is attracted and not attracted, respectively.
            """, is_attracted_trait=TunableReference(description="""
                Reference to the trait that denotes that the Sim is attracted to this gender.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)), not_attracted_trait=TunableReference(description="""
                Reference to the trait that denotes that the Sim is not attracted to this gender.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT))))
    enable_autogeneration_same_sex_preference = False
    ENABLE_AUTOGENERATION_SAME_SEX_PREFERENCE_THRESHOLD = Tunable(description="""
        A value that, once crossed, indicates the player's allowance of same-
        sex relationships with townie auto-generation.
        """, tunable_type=float, default=1.0)
    ENABLED_AUTOGENERATION_SAME_SEX_PREFERENCE_WEIGHTS = TunableMapping(description="""
        An alternative weightings mapping for the weighted random chance of sexual
        attraction after a romantic same-sex relationship has been kindled.
        """, key_type=TunableEnumEntry(description="""
            The gender to index the AttractionStatus list to.
            """, tunable_type=sims.sim_info_types.Gender, default=sims.sim_info_types.Gender.MALE), value_type=TunableList(description="""
            A weightings list for the weighted random choice of sexual attraction.
            """, tunable=TunableTuple(description="""
                A mapping between whether we're attracted to this gender and the desired weight.
                """, attraction_status=TunableEnumEntry(description="""
                Whether the Sim is attracted to this gender or not.
                """, tunable_type=AttractionStatus, default=AttractionStatus.ATTRACTED), weight=Tunable(description="""
                    The weight to denote the percentage of NPCs we want to exist with this sexual attraction.
                    """, tunable_type=int, default=0))))
    ENABLED_AUTOGENERATION_EXPLORING_SEXUALITY_WEIGHTS = TunableList(description="""
        An alternative weightings list for the weighted random choice of sexuality
        exploration after a romantic same-sex relationship has been kindled.
        """, tunable=TunableTuple(description="""
            A mapping between whether we're exploring sexuality and the desired weight.
            """, exploring_sexuality=TunableEnumEntry(description="""
                Whether Sim should be exploring or not exploring their sexuality.
                """, tunable_type=ExploringOptionsStatus, default=ExploringOptionsStatus.EXPLORING), weight=Tunable(description="""
                The weight to denote the percentage of NPCs we want to exist with this trait.
                """, tunable_type=int, default=0)))
    MALE_CLOTHING_PREFERENCE_TRAIT = TunableReference(description="""
        The trait that signifies that this sim prefers to wear male clothing.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT))
    FEMALE_CLOTHING_PREFERENCE_TRAIT = TunableReference(description="""
        The trait that signifies that this sim prefers to wear female clothing.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT))
    GENDERED_CLOTHING_PREFERENCE_TAGS = TunableMapping(description="""
        A mapping between gender preference trait and the tag associated with CAS items indicating gendered clothing type.
        """, key_type=TunableEnumEntry(description="""
            The Clothing Preference Gender related to the provided tag (not necessarily the gender of the Sim.)
            """, tunable_type=sims.sim_info_types.Gender, default=sims.sim_info_types.Gender.MALE), value_type=TunableEnumWithFilter(tunable_type=tag.Tag, default=tag.Tag.INVALID, filter_prefixes=('GenderAppropriate',)))

    @classmethod
    def get_preference_traits(cls):
        romantic_traits = []
        woohoo_traits = []
        for trait_tuple in GlobalGenderPreferenceTuning.ROMANTIC_PREFERENCE_TRAITS_MAPPING.values():
            romantic_traits.extend([trait_tuple.is_attracted_trait, trait_tuple.not_attracted_trait])
        for trait_tuple in GlobalGenderPreferenceTuning.WOOHOO_PREFERENCE_TRAITS_MAPPING.values():
            woohoo_traits.extend([trait_tuple.is_attracted_trait, trait_tuple.not_attracted_trait])
        return (romantic_traits, woohoo_traits)

