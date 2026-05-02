# Decompiled with unpyc3
from buffs.tunable import TunableBuffReference
from event_testing.tests import TunableTestSet
from sims.outfits.outfit_enums import OutfitCategory, OutfitChangeReason
from sims.sim_info_types import Species
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableList, TunableEnumEntry, TunableMapping, TunableTuple, OptionalTunable, TunableEnumWithFilter, TunableReference
from tag import Tag
import services
import sims4.resources
logger = sims4.log.Logger('OutfitTuning')

class OutfitTuning:

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value, **kwargs):
        from sims.outfits.outfit_interactions import OutfitChangeSelfInteraction
        interaction_manager = services.get_instance_manager(sims4.resources.Types.INTERACTION)
        outfit_tags = set()
        for interaction in interaction_manager.types.values():
            if issubclass(interaction, OutfitChangeSelfInteraction):
                outfit_tags.update(interaction.outfit_change_type.get_outfit_tags())
        if not outfit_tags:
            return
        missing_keys = outfit_tags - value.keys()
        if missing_keys:
            logger.error('Outfit Tags {} tuned in a OutfitChangeSelfInteraction are missing from COSTUMES_LOCALIZATION_TUNING', missing_keys, owner='camilogarcia')

    INAPPROPRIATE_STREETWEAR = TunableList(description="""
        A list of outfit categories inappropriate for wearing on open streets.
        If the Sim is in one of these categories when they first decided to go
        off-lot, they will switch out of it beforehand.
        """, tunable=TunableEnumEntry(tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY))
    OUTFIT_CATEGORY_TUNING = TunableMapping(description="""
        Define attributes specific to each of the existing outfit categories.
        """, key_type=OutfitCategory, value_type=TunableTuple(description="""
            Data specific to the outfit category.
            """, save_outfit_category=OptionalTunable(description="""
                If set to 'save_this_category', a Sim saved while wearing this
                outfit category will change back into this outfit category on
                load.
                
                e.g.: you're tuning Everyday outfit, which is set as
                save_this_category, meaning a sim wearing everyday will still be
                wearing everyday on load.
                
                Otherwise, you can set to save_as_different_category, which
                allows you to specific another outfit category for the sim to be
                saved in instead of this category.
                
                e.g.: if tuning Bathing category, if the sim is in the bathing
                category, set this to Everyday so that when the sim loads back
                up, the sim will be in Everyday wear instead of naked.
                """, tunable=TunableEnumEntry(description="""
                    The outfit category to save as instead of this category.
                    """, tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY), disabled_name='save_this_category', enabled_name='save_as_different_category'), buffs=TunableList(description="""
                List of buffs given to sim while in this outfit category.
                """, tunable=TunableBuffReference(description="""
                    Buff that will get added to sim.
                    """, pack_safe=True))))
    COSTUMES_LOCALIZATION_TUNING = TunableMapping(description="""
        Mapping of tags for sim costumes to localization strings.  This will be
        used for pie menu interactions when we want to switch to this specific
        custom costume tags.
        """, key_type=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=('uniform', 'outfitcategory', 'style'), default=Tag.INVALID, pack_safe=True), value_type=TunableLocalizedStringFactory(), verify_tunable_callback=_verify_tunable_callback)
    OUTFIT_CHANGE_ANIMATIONS = TunableMapping(description="""
        Mapping for which animations to use when switching into an outfit by species.
        """, key_type=Species, key_name='Species', value_type=TunableReference(description="""
            The animation element containing the ASM for animating
            changing outfits for this species.
            """, manager=services.get_instance_manager(sims4.resources.Types.ANIMATION), class_restrictions=('AnimationElement',), pack_safe=True), value_name='AnimationElement')
    OUTFIT_CHANGE_REASONS = TunableMapping(description="""
        Define the outfits that correspond to specific Outfit Change Reasons.
        """, key_type=OutfitChangeReason, value_type=TunableList(description="""
            A list of test and Outfit Category pairs. The outfit corresponding to the
            first passing test is selected.
            """, tunable=TunableTuple(description="""
                A test and Outfit Category pair.
                """, tests=TunableTestSet(), outfit_category=TunableEnumEntry(description="""
                    Should the associated test pass, the Outfit Category to
                    switch into for the specified reason.
                    """, tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY))), key_name='OutfitChangeReason', value_name='TunableMappings')
    LOOT_ON_OUTFIT_CHANGE = TunableList(description="""
        Loot that will be applied every time a Sim changes their outfit (right before)
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), unique_entries=True)

