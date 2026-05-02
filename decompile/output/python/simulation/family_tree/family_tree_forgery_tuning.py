# Decompiled with unpyc3
import services
import sims4.log
from event_testing.tests import TunableTestSet
from interactions.utils.tunable_icon import TunableIconFactory
from relationships.relationship_enums import RelationshipType
from sims4.resources import Types
from sims4.tuning.tunable import TunablePackSafeReference, TunableEnumSet, TunableList, TunableReference, TunableTuple, OptionalTunable
from ui.ui_dialog_picker import UiSimPicker

class FamilyTreeForgeryTunables:
    POTENTIAL_ORIGIN_SIMS_FILTER = TunablePackSafeReference(description="""
        A reference to a SimFilter that will be used to find 
        potential origin Sims to forge based on relationship to the owner sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))
    POTENTIAL_TARGET_SIMS_FILTER = TunablePackSafeReference(description="""
        A reference to a SimFilter that will be used to find 
        potential target Sims to forge on relationship to the owner sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))
    GET_SIM_DIALOG = UiSimPicker.TunableFactory(description="""
        The picker dialog to show when picking Sims to forge the family tree.
        """)
    FORGEABLE_FAMILY_TYPES = TunableEnumSet(description="""
        A list of the types of family relation that can be used for the forgery
        """, enum_type=RelationshipType, enum_default=RelationshipType.NONE)
    LOOT_ON_FORGERY_COMPLETE = TunableList(description="""
        Loots to happen when the forgery is applied
        """, tunable=TunableReference(description="""
            Loot to happen when the forgery is applied
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    FORGERY_SECRET = TunablePackSafeReference(description="""
        The tuning for the secret that the forger Sim will create
        """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',))
    SECRET_CHILD_SECRET = TunablePackSafeReference(description="""
        The tuning for the secret that will be created as result of a secret child being born.
        """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',))
    LOOT_ON_SECRET_CHILD_FORGED = TunableList(description="""
        Loots to happen when the the secret child is born and the spouse is the chosen parent
        """, tunable=TunableReference(description="""
            Loot to happen when the the secret child is born and set as secret
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    LOOT_ON_SECRET_CHILD_TRUTH = TunableList(description="""
        Loots to happen when the the secret child is born and the bio-parent is the chosen parent
        """, tunable=TunableReference(description="""
            Loot to happen when the the secret child is born but revealed
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    RELBIT_SECRET_PARENT = TunablePackSafeReference(description="""
        The relbit for the parent of a secret child. 
        They don't have the real parent relbit.
        Do not apply or loot this relbit directly! It is applied and removed to the Sims via code.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    RELBIT_SECRET_CHILD = TunablePackSafeReference(description="""
        The relbit for the the secret child of a hidden bio-parent (non-pregnancy).
        They don't have the real child relbit.
        Do not apply or loot this relbit directly! It is applied and removed to the Sims via code.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    SECRET_CHILD_GENERATION_TEST = TunableTestSet(description="""
       Test to check if a pregnancy is setup so that it might result in the birth of a secret child.
       Actor is the Pregnant Sim and Target/PregnancyPartner is the other bio parent. 
       """)
    PREMADE_SECRET_CHILDREN = TunableList(description="""
        Forgery connections between premade and ancestor Sims
        Make sure the SECRET_CHILD, SECRET_PARENT, CHILD and PARENT connection flags are set up in
        the FAMILY_RELATIONS_FIXUP of the Premade Sim Relationships
        """, tunable=TunableTuple(description="""
            Forgery connections between premade and ancestor Sims
            Make sure the SECRET_CHILD, SECRET_PARENT, CHILD and PARENT connection flags are set up in
            the FAMILY_RELATIONS_FIXUP of the Premade Sim Relationships
            """, child_sim=TunablePackSafeReference(description="""
                The Child Sim
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE)), pregnant_sim=TunablePackSafeReference(description="""
                The Sim that got pregnant with this child
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE)), secret_parent_sim=TunablePackSafeReference(description="""
                The hidden Bio Parent who's gonna be a secret parent. 
                If there isn't supposed to be one it should be set as the same as the Pregnant Sim.
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE)), forged_spouse_sim=OptionalTunable(TunablePackSafeReference(description="""
                The spouse of the Pregnant Sim that is being announced as the (forged) parent
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE)))))
    NONEXISTENT_SIM_ICON = TunableIconFactory(description="""
        Icon to show for sims that have been generated just to connect sims in the forgery UI sim picker.
        """, pack_safe=True)

