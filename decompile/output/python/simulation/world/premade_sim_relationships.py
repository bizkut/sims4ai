# Decompiled with unpyc3
from _collections import defaultdict
from event_testing.resolver import DoubleSimResolver
from family_tree.family_tree_enums import FamilyRelationBitFlags
from filters.sim_template import SimTemplateType
from sims4.tuning.tunable import TunableTuple, TunableList, TunablePackSafeReference, TunableEnumFlags, Tunable
import services
import sims4.log
logger = sims4.log.Logger('PremadeSimRelationships', default_owner='tingyul')

class PremadeSimRelationships:

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value):
        pairs = set()
        for entry in value:
            a = entry.sim_a
            b = entry.sim_b
            if not a is None:
                if b is None:
                    continue
                if entry.relationship_loot is None:
                    logger.error('Premade Sims have relationship loot in unloaded pack. a: {}, b: {}', a.__name__, b.__name__)
                elif a is b:
                    logger.error('Premade Sim has rel with himself/herself. a: {}, b: {}', a.__name__, b.__name__)
                else:
                    key = (a.guid64, b.guid64)
                    if key in pairs:
                        logger.error('Multiple rel tuning between preamde Sims. a: {}, b: {}', a.__name__, b.__name__)
                    pairs.add(key)

    RELATIONSHIP_MAP = TunableList(description="""
        Relationship to give between premade Sims in different households.
        """, tunable=TunableTuple(description="""
            Two Sims and a loot. The two Sims must be in different premade
            households, and there can only be one entry per pair of Sims.
            """, sim_a=TunablePackSafeReference(description="""
                Relationship Loot uses this Sim as Actor.
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE), class_restrictions=('PremadeSimTemplate',)), sim_b=TunablePackSafeReference(description="""
                Relationship Loot uses this Sim as TargetSim.
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE), class_restrictions=('PremadeSimTemplate',)), relationship_loot=TunablePackSafeReference(description="""
                Loot that contains relationship to add between the two Sims.
                Sim A is Actor and Sim B is TargetSim.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), verify_tunable_callback=_verify_tunable_callback)
    FAMILY_RELATIONS_FIXUP = TunableList(description="""
        Relationship to give between premade Sims or Ancestors.
        """, tunable=TunableTuple(description="""
            Two Sims and a FamilyRelationFlag.
            """, sim_a=TunablePackSafeReference(description="""
                Family Relationship to create from sim_a to sim_b (sim_a being parent of sim_b)
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE)), sim_b=TunablePackSafeReference(description="""
                Family Relationship to create that sim_b will receive from sim_a (sim_b becoming child of sim_a if flag is Parent)
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE)), flag=TunableEnumFlags(description="""
                FamilyRelationBitFlag to add from sim_a to sim_b
                ex: Sim_A Parent of Sim_B
                """, enum_type=FamilyRelationBitFlags, default=FamilyRelationBitFlags.NONE, invalid_enums=(FamilyRelationBitFlags.NONE,), minlength=1), apply_on_legacy_saves=Tunable(description="""
                This relation will be applied even if the sims are already present in the save.
                """, tunable_type=bool, default=False)))

    @classmethod
    def apply_relationships(cls, premade_sim_infos):
        loot_matrix = defaultdict(dict)
        for entry in PremadeSimRelationships.RELATIONSHIP_MAP:
            if not entry.sim_a is None:
                if entry.sim_b is None:
                    continue
                loot_matrix[entry.sim_a][entry.sim_b] = entry.relationship_loot
        for (premade_sim_template, sim_info) in premade_sim_infos.items():
            if premade_sim_template not in loot_matrix:
                continue
            for (other_template, rel_loot) in loot_matrix[premade_sim_template].items():
                if other_template not in premade_sim_infos:
                    continue
                other_sim_info = premade_sim_infos[other_template]
                resolver = DoubleSimResolver(sim_info, other_sim_info)
                rel_loot.apply_to_resolver(resolver)

    @classmethod
    def apply_family_relations_fixup(cls, new_sims):
        family_tree_service = services.family_tree_service()
        for family_relation in PremadeSimRelationships.FAMILY_RELATIONS_FIXUP:
            sim_a = family_relation.sim_a
            sim_b = family_relation.sim_b
            if not sim_a is None:
                if sim_b is None:
                    continue
                if family_tree_service.has_premade_fixup_relationship_processed(sim_a.guid64, sim_b.guid64):
                    continue
                sim_id_a = 0
                sim_id_b = 0
                is_sim_a_ancestor = True if sim_a.template_type == SimTemplateType.PREMADE_ANCESTOR else False
                is_sim_b_ancestor = True if sim_b.template_type == SimTemplateType.PREMADE_ANCESTOR else False

                def get_existing_sim_id(requested_sim, apply_on_legacy_save:bool) -> int:
                    sim_info = new_sims.get(requested_sim)
                    if sim_info is not None:
                        return sim_info.sim_id
                    if apply_on_legacy_save:
                        for sim_info in services.sim_info_manager().values():
                            if sim_info.sim_template_id == requested_sim.guid64:
                                return sim_info.sim_id
                    return 0

                if not is_sim_a_ancestor:
                    sim_id_a = get_existing_sim_id(sim_a, family_relation.apply_on_legacy_saves)
                    if sim_id_a == 0:
                        family_tree_service.consider_fixup_relationship_applied(sim_a.guid64, sim_b.guid64)
                    elif not is_sim_b_ancestor:
                        sim_id_b = get_existing_sim_id(sim_b, family_relation.apply_on_legacy_saves)
                        if sim_id_b == 0:
                            family_tree_service.consider_fixup_relationship_applied(sim_a.guid64, sim_b.guid64)
                        else:
                            if is_sim_a_ancestor:
                                if sim_a.guid64 in family_tree_service.premade_ancestors:
                                    sim_id_a = family_tree_service.premade_ancestors[sim_a.guid64]
                                elif sim_a.template_type == SimTemplateType.PREMADE_ANCESTOR:
                                    sim_id_a = family_tree_service.create_ancestor(sim_a)
                            if is_sim_b_ancestor:
                                if sim_b.guid64 in family_tree_service.premade_ancestors:
                                    sim_id_b = family_tree_service.premade_ancestors[sim_b.guid64]
                                elif sim_b.template_type == SimTemplateType.PREMADE_ANCESTOR:
                                    sim_id_b = family_tree_service.create_ancestor(sim_b)
                            if sim_id_a != 0 and sim_id_b != 0:
                                family_tree_service.create_premade_fixup_relationship(sim_id_a, sim_a.guid64, sim_id_b, sim_b.guid64, family_relation.flag)
                    else:
                        if is_sim_a_ancestor:
                            if sim_a.guid64 in family_tree_service.premade_ancestors:
                                sim_id_a = family_tree_service.premade_ancestors[sim_a.guid64]
                            elif sim_a.template_type == SimTemplateType.PREMADE_ANCESTOR:
                                sim_id_a = family_tree_service.create_ancestor(sim_a)
                        if is_sim_b_ancestor:
                            if sim_b.guid64 in family_tree_service.premade_ancestors:
                                sim_id_b = family_tree_service.premade_ancestors[sim_b.guid64]
                            elif sim_b.template_type == SimTemplateType.PREMADE_ANCESTOR:
                                sim_id_b = family_tree_service.create_ancestor(sim_b)
                        if sim_id_a != 0 and sim_id_b != 0:
                            family_tree_service.create_premade_fixup_relationship(sim_id_a, sim_a.guid64, sim_id_b, sim_b.guid64, family_relation.flag)
                elif not is_sim_b_ancestor:
                    sim_id_b = get_existing_sim_id(sim_b, family_relation.apply_on_legacy_saves)
                    if sim_id_b == 0:
                        family_tree_service.consider_fixup_relationship_applied(sim_a.guid64, sim_b.guid64)
                    else:
                        if is_sim_a_ancestor:
                            if sim_a.guid64 in family_tree_service.premade_ancestors:
                                sim_id_a = family_tree_service.premade_ancestors[sim_a.guid64]
                            elif sim_a.template_type == SimTemplateType.PREMADE_ANCESTOR:
                                sim_id_a = family_tree_service.create_ancestor(sim_a)
                        if is_sim_b_ancestor:
                            if sim_b.guid64 in family_tree_service.premade_ancestors:
                                sim_id_b = family_tree_service.premade_ancestors[sim_b.guid64]
                            elif sim_b.template_type == SimTemplateType.PREMADE_ANCESTOR:
                                sim_id_b = family_tree_service.create_ancestor(sim_b)
                        if sim_id_a != 0 and sim_id_b != 0:
                            family_tree_service.create_premade_fixup_relationship(sim_id_a, sim_a.guid64, sim_id_b, sim_b.guid64, family_relation.flag)
                else:
                    if is_sim_a_ancestor:
                        if sim_a.guid64 in family_tree_service.premade_ancestors:
                            sim_id_a = family_tree_service.premade_ancestors[sim_a.guid64]
                        elif sim_a.template_type == SimTemplateType.PREMADE_ANCESTOR:
                            sim_id_a = family_tree_service.create_ancestor(sim_a)
                    if is_sim_b_ancestor:
                        if sim_b.guid64 in family_tree_service.premade_ancestors:
                            sim_id_b = family_tree_service.premade_ancestors[sim_b.guid64]
                        elif sim_b.template_type == SimTemplateType.PREMADE_ANCESTOR:
                            sim_id_b = family_tree_service.create_ancestor(sim_b)
                    if sim_id_a != 0 and sim_id_b != 0:
                        family_tree_service.create_premade_fixup_relationship(sim_id_a, sim_a.guid64, sim_id_b, sim_b.guid64, family_relation.flag)

