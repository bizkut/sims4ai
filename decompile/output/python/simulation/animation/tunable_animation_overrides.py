# Decompiled with unpyc3
import services
import sims4.resources
from animation.animation_constants import InteractionAsmType
from animation.animation_overrides_tuning import TunableRequiredSlotOverride, TunablePostureManifestOverrideValue, TunablePostureManifestOverrideKey, TunableParameterMapping
from animation.animation_utils import AnimationOverrides
from balloon.tunable_balloon import TunableBalloon
from event_testing.tests import TunableTestSet
from interactions import ParticipantTypeReactionlet, ParticipantType, ParticipantTypeSingle
from interactions.utils.animation_selector import TunableAnimationSelector
from objects.props.prop_share_override import PropShareOverride
from sims4.tuning.tunable import TunableFactory, OptionalTunable, Tunable, TunableList, TunableTuple, TunableReference, TunableMapping, TunableResourceKey, TunableEnumEntry
from sims4.tuning.tunable_base import SourceQueries, SourceSubQueries
from sims4.tuning.tunable_hash import TunableStringHash32
from singletons import DEFAULT, UNSET
from tag import TunableTag
from tunable_utils.tunable_offset import TunableOffset
import sims4.log
logger = sims4.log.Logger('Tunable Animation Overrides')

class TunableAnimationOverrides(TunableFactory):

    @staticmethod
    def verify_tunable_callback(instance_class, tunable_name, source, *, props, **kwargs):
        for (key, value) in props.items():
            if value.alternative_prop_definitions is None:
                continue
            if value.alternative_prop_definitions.favorite_object_in_inventory and value.alternative_prop_definitions.favorite_object_by_definition:
                logger.error('Only one alternative prop definition can be set at a time in {}', props)

    @staticmethod
    def _factory(*args, manifests, **kwargs):
        if manifests is not None:
            key_name = 'key'
            value_name = 'value'
            manifests_dict = {}
            for item in manifests:
                key = getattr(item, key_name)
                if key in manifests_dict:
                    import sims4.tuning.tunable
                    sims4.tuning.tunable.logger.error('Multiple values specified for {} in manifests in an animation overrides block.', key)
                else:
                    manifests_dict[key] = getattr(item, value_name)
        else:
            manifests_dict = None
        return AnimationOverrides(*args, manifests=manifests_dict, **kwargs)

    FACTORY_TYPE = _factory
    __slots__ = ('_initialized',)
    _intern_cache = {}

    def __new__(cls, *args, asm_source=None, state_source=None, allow_reactionlets=True, override_animation_context=False, participant_enum_override=DEFAULT, **kwargs):
        key = (asm_source, state_source, allow_reactionlets, override_animation_context, participant_enum_override)
        if key in cls._intern_cache:
            return cls._intern_cache[key]
        instance = super().__new__(cls)
        cls._intern_cache[key] = instance
        instance._initialized = False
        return instance

    def __init__(self, asm_source=None, state_source=None, allow_reactionlets=True, override_animation_context=False, participant_enum_override=DEFAULT, description='Overrides to apply to the animation request.', **kwargs):
        if self._initialized:
            return
        self._initialized = True
        if asm_source is not None:
            asm_source = '../../../' + asm_source
            clip_actor_asm_source = asm_source
            vfx_sub_query = SourceSubQueries.ClipEffectName
            sound_sub_query = SourceSubQueries.ClipSoundName
            if state_source is not None:
                last_slash_index = clip_actor_asm_source.rfind('/')
                clip_actor_state_source = clip_actor_asm_source[:last_slash_index + 1] + state_source
                clip_actor_state_source = '../' + clip_actor_state_source
                clip_actor_state_source = SourceQueries.ASMClip.format(clip_actor_state_source)
        else:
            clip_actor_asm_source = None
            clip_actor_state_source = None
            vfx_sub_query = None
            sound_sub_query = None
        if participant_enum_override is DEFAULT:
            participant_enum_override = (ParticipantTypeReactionlet, ParticipantTypeReactionlet.Invalid)
        if allow_reactionlets:
            kwargs['reactionlet'] = OptionalTunable(TunableAnimationSelector(description="""
                Reactionlets are short, one-shot animations that are triggered 
                via x-event.
                X-events are markers in clips that can trigger an in-game 
                effect that is timed perfectly with the clip. Ex: This is how 
                we trigger laughter at the exact moment of the punchline of a 
                Joke
                It is EXTREMELY important that only content authored and 
                configured by animators to be used as a Reactionlet gets 
                hooked up as Reactionlet content. If this rule is violated, 
                crazy things will happen including the client and server losing 
                time sync. 
                """, interaction_asm_type=InteractionAsmType.Reactionlet, override_animation_context=True, participant_enum_override=participant_enum_override))
        super().__init__(params=TunableParameterMapping(description="""
                This tuning is used for overriding parameters on the ASM to 
                specific values.
                These will take precedence over those same settings coming from 
                runtime so be careful!
                You can enter a number of overrides as key/value pairs:
                Name is the name of the parameter as it appears in the ASM.
                Value is the value to set on the ASM.
                Make sure to get the type right. Parameters are either 
                booleans, enums, or strings.
                Ex: The most common usage of this field is when tuning the 
                custom parameters on specific objects, such as the objectName 
                parameter. 
                """), vfx=TunableMapping(description="""
                VFX overrides for this animation. The key is the effect's actor
                name. Please note, this is not the name of the vfx that would
                normally play. This is the name of the actor in the ASM that is
                associated to a specific effect.
                """, key_name='original_effect', value_name='replacement_effect', value_type=TunableTuple(description="""
                    Override data for the specified effect actor.
                    """, effect=OptionalTunable(description="""
                        Override the actual effect that is meant to be played.
                        It can be left None to stop the effect from playing
                        """, disabled_name='no_effect', enabled_name='play_effect', tunable=Tunable(tunable_type=str, default='')), mirrored_effect=OptionalTunable(description="""
                        If enabled and the is_mirrored parameter comes through
                        as True, we will play this effect instead of the tuned
                        override. NOTE: if you tune this, the non-mirrored
                        version must also be tuned in the regular effect
                        override for it to play. For example, the Bubble Bottle
                        needs to play mirrored effects for left handed Sims,
                        but if we don't override the effect and still want to
                        play a mirrored version, we need to specify the
                        original effect so we don't play nothing.
                        """, tunable=Tunable(description="""
                            The name of the mirrored effect.
                            """, tunable_type=str, default='')), effect_joint=OptionalTunable(description="""
                        Overrides the effect joint of the VFX.  Use this
                        specify a different joint name to attach the effect to.
                        """, disabled_name='no_override', enabled_name='override_joint', tunable=TunableStringHash32()), target_joint=OptionalTunable(description="""
                        Overrides the target joint of the VFX.  This is used in
                        case of attractors where we want the effect to target a
                        different place per object on the same animation
                        """, disabled_name='no_override', enabled_name='override_joint', tunable=TunableStringHash32()), target_joint_offset=OptionalTunable(description="""
                        Overrides the target joint offset of the VFX.  
                        This is used in case of point to point VFX where
                        we want the effect to reach a destination
                        offset from the target joint.
                        """, disabled_name='no_override', enabled_name='override_offset', tunable=TunableOffset()), callback_event_id=OptionalTunable(description="""
                        Specifies a callback xevt id we want the vfx to trigger
                        when it fulfills a contracted duty.
                        
                        For example, it can call this xevt on point-to-point vfx
                        if the effect reaches the target event.
                        """, tunable=Tunable(int, 0))), key_type=Tunable(str, None, source_location=clip_actor_asm_source, source_query=clip_actor_state_source, source_sub_query=vfx_sub_query), allow_none=True), sounds=TunableMapping(description='The sound overrides.', key_name='original_sound', value_name='replacement_sound', value_type=OptionalTunable(disabled_name='no_sound', enabled_name='play_sound', disabled_value=UNSET, tunable=TunableResourceKey(None, (sims4.resources.Types.PROPX,), description='The sound to play.')), key_type=Tunable(str, None, source_location=clip_actor_asm_source, source_query=clip_actor_state_source, source_sub_query=sound_sub_query)), props=TunableMapping(description="""
                The props overrides.
                """, value_type=TunableTuple(definition=TunableReference(description="""
                        The object to create to replace the prop
                        """, manager=services.definition_manager(), pack_safe=True), alternative_prop_definitions=OptionalTunable(description="""
                        If enabled, allows tuning other ways to override the prop.
                        If none of these ways work, the tuned Definition will
                        be used as a fallback.
                        """, tunable=TunableTuple(description="""
                            Other ways to get a definition ID to override the prop.
                            """, favorite_object_in_inventory=OptionalTunable(description="""
                                If enabled, allows looking for and using a 
                                favorite object in the Sim's inventory.
                                """, tunable=TunableTuple(description="""
                                    """, favorite_tag=TunableTag(description="""
                                        If the Sim has a favorite object of this type 
                                        currently in their inventory, it will be used 
                                        as the prop override.
                                        
                                        If the Sim doesn't have a favorite of this 
                                        type, or their favorite is not currently in 
                                        their inventory, a random object found in 
                                        their inventory with this tag will be used 
                                        as the prop override.
                                        
                                        If there aren't any objects with this tag in 
                                        the Sim's inventory then the prop override 
                                        will fall back to the tuned Definition.
                                        """, filter_prefixes=('Func',)), actor_asm_name=Tunable(description="""
                                        The name of the actor in the ASM. This is 
                                        usually 'x' or 'y'.
                                        """, tunable_type=str, default='x'), random_choice_tests=TunableTestSet(description="""
                                        Objects with the favorite tag to be randomly chosen from inventory
                                        should pass these tests first.
                                        """))), favorite_object_by_definition=OptionalTunable(description="""
                                If enabled, looks for a favorite object not
                                necessarily in the Sim's inventory.
                                """, tunable=TunableTuple(description="""
                                    Tuple to hold the favorite tag to search for and the 
                                    actor ASM name.
                                    """, favorite_tag=TunableTag(description="""
                                        If the Sim has a favorite object of this type
                                        it will be set as the favorite.
                                        
                                        If it does not, the tuned definition will be set instead.
                                        """, filter_prefixes=('Func',)), actor_asm_name=Tunable(description="""
                                        The name of the actor in the ASM. This is 
                                        usually 'x' or 'y'.
                                        """, tunable_type=str, default='x'))), object_by_participant=OptionalTunable(description="""
                                If enabled, select the object based on a participant type.
                                """, tunable=TunableEnumEntry(description="""
                                    ParticipantType used to get the object.
                                    """, tunable_type=ParticipantType, default=ParticipantType.PickedObject)), replacement_object_based_on_participant=OptionalTunable(description="""
                                If enabled, define a relationship between the participant and a replacement prop. 
                                We use this during proposals to swap the ring prop from the picker object (a ring on a 
                                stand) to tuned object (a ring without the stand).
                                This tuning will be ignored if object_by_participant already tuned.
                                """, tunable=TunableTuple(description="""
                                    Define the participant and give a list of objects and the replacement prop each one
                                    of the objects relates to.
                                    """, participant=TunableEnumEntry(description="""
                                        ParticipantType used to get the object.
                                        """, tunable_type=ParticipantType, default=ParticipantType.PickedObject), prop_replacement_map=TunableMapping(description="""
                                        A mapping of participant object to the new replacement prop.
                                        """, key_name='participant_object', key_type=TunableReference(description="""
                                            The object that we want to replace
                                            """, manager=services.definition_manager(), pack_safe=True), value_name='replacement_object', value_type=TunableReference(description="""
                                            The object that replaces and will appear in the animation
                                            """, manager=services.definition_manager(), pack_safe=True)))), object_by_tests=OptionalTunable(description="""
                                If set we will override the definition reference with the definition that passes the tests.
                                If none of them passes we take de definition by default. 
                                """, tunable=TunableList(tunable=TunableTuple(description="""
                                        A set of tests that need to pass for the definition to have the
                                        tuned preference.
                                        """, definition=TunableReference(description="""
                                        The object to create to replace the prop
                                        """, manager=services.definition_manager(), pack_safe=True), tests=TunableTestSet(description="""
                                            A set of tests that need to pass for the Sim to have the
                                            tuned preference.
                                            """)))))), from_actor=Tunable(description="""
                        The actor name inside the asm to copy the state over.
                        """, tunable_type=str, default=None), from_participant=OptionalTunable(description="""
                        The participant to copy the state over
                        """, tunable=TunableEnumEntry(description="""
                            The participant type that will be used to get the participant
                            that will provide the override value.
                            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Object)), states_to_override=TunableList(description="""
                        A list of states that will be transferred from
                        the specified actor to the overridden prop.
                        """, tunable=TunableReference(description="""
                            The state to apply on the props from the actor listed above.
                            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState', pack_safe=True)), special_cases=TunableTuple(description="""
                        Tuning for special case prop overrides.
                        """, set_baby_cloth_from_actor=OptionalTunable(description="""
                            If tuned, will set the baby's outfit based on a 
                            baby that is already an actor in the asm.
                            """, tunable=Tunable(tunable_type=str, default=None))), sharing=OptionalTunable(description="""
                        If enabled, this prop may be shared across ASMs.
                        """, tunable=PropShareOverride.TunableFactory()), set_as_actor=OptionalTunable(description="""
                        If enabled the prop defined by override will be set
                        as an actor of the ASM.
                        This is used in cases like setting the chopsticks prop
                        on the eat ASM.  In this ASM the chopsticks are set as 
                        an Object actor so they can animate. Currently we do
                        not support props playing their own animations.  
                        """, tunable=Tunable(description="""
                            Actor name that will be used on the ASM for the 
                            prop animation.
                            """, tunable_type=str, default=None), enabled_name='actor_name'))), prop_state_values=TunableMapping(description="""
                Tunable mapping from a prop actor name to a list of state
                values to set. If conflicting data is tuned both here and in
                the \"props\" field, the data inside \"props\" will override the
                data tuned here.
                """, value_type=TunableList(description="""
                    A list of state values that will be set on the specified
                    actor.
                    """, tunable=TunableReference(description="""
                        A new state value to apply to prop_actor.
                        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))), manifests=TunableList(description="""
                Manifests is a complex and seldom used override that lets you 
                change entries in the posture manifest from the ASM.
                You can see how the fields, Actor, Family, Level, Specific, 
                Left, Right, Back, and Surface, match the manifest entries in
                the ASM. 
                """, tunable=TunableTuple(key=TunablePostureManifestOverrideKey(asm_source=asm_source), value=TunablePostureManifestOverrideValue(asm_source=asm_source))), required_slots=TunableList(TunableRequiredSlotOverride(asm_source=asm_source), description='Required slot overrides'), balloons=OptionalTunable(TunableList(description="""
                Balloons lets you add thought and talk balloons to animations. 
                This is a great way to put extra flavor into animations and 
                helps us stretch our content by creating combinations.
                Balloon Animation Target is the participant who should display 
                the balloon.
                Balloon Choices is a reference to the balloon to display, which 
                is its own tunable type.
                Balloon Delay (and Random Offset) is how long, in real seconds, 
                to delay this balloon after the animation starts.  Note: for 
                looping animations, the balloon will always play immediately 
                due to a code limitation.
                Balloon Target is for showing a balloon of a Sim or Object. 
                Set this to the participant type to show. This setting 
                overrides Balloon Choices. 
                """, tunable=TunableBalloon())), animation_context=Tunable(description="""
                Animation Context - If checked, this animation will get a fresh 
                animation context instead of reusing the animation context of 
                its Interaction.
                Normally, animation contexts are shared across an entire Super 
                Interaction. This allows mixers to use a fresh animation 
                context.
                Ex: If a mixer creates a prop, using a fresh animation context 
                will cause that prop to be destroyed when the mixer finishes, 
                whereas re-using an existing animation context will cause the 
                prop to stick around until the mixer's SI is done. 
                """, tunable_type=bool, default=override_animation_context), description=description, verify_tunable_callback=TunableAnimationOverrides.verify_tunable_callback, **kwargs)

class TunableAnimationObjectOverrides(TunableAnimationOverrides):
    LOCKED_ARGS = {'manifests': None, 'required_slots': None, 'balloons': None, 'reactionlet': None}

    def __init__(self, description='Animation overrides to apply to every ASM to which this object is added.', **kwargs):
        super().__init__(locked_args=TunableAnimationObjectOverrides.LOCKED_ARGS, **kwargs)

