# Decompiled with unpyc3
from buffs import BuffPolarity
from buffs.tunable import TunableBuffReference
from sims import sim_info_types
from sims4.localization import TunableLocalizedString
from sims4.resources import Types
from sims4.tuning.geometric import TunableVector3
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableMapping, TunableReference, TunableTuple, TunableList, OptionalTunable, AutoFactoryInit, HasTunableSingletonFactory, TunableResourceKey, TunableEnumEntry, TunableColor, TunableRange, TunableVariant
from sims4.tuning.tunable_base import SourceQueries, ExportModes, GroupNames
from sims4.utils import classproperty
from statistics.base_statistic import logger
import services
import sims4

class TunableModifiers(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(add_modifier=Tunable(description="""
                The modifier to add to a value
                """, tunable_type=float, default=0), multiply_modifier=Tunable(description="""
                The modifier to multiply a value by
                """, tunable_type=float, default=1))

class TunableEnvironmentScoreModifiers(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'mood_modifiers': TunableMapping(description="""
                Modifiers to apply to a given Mood for the environment scoring of an object.
                """, key_type=TunableReference(description="""
                    The Mood we want to modify for objects in question.
                    """, manager=services.get_instance_manager(sims4.resources.Types.MOOD)), value_type=TunableModifiers(description="""
                    Modifiers to apply to an object's environment score
                    """), key_name='mood', value_name='modifiers'), 'negative_modifiers': OptionalTunable(description="""
                Modifiers for an object's negative environment score
                """, tunable=TunableModifiers(), enabled_by_default=False), 'positive_modifiers': OptionalTunable(description="""
                Modifiers for an object's positive environment score
                """, tunable=TunableModifiers(), enabled_by_default=False)}
    DEFAULT_MODIFIERS = (0, 1)

    def combine_modifiers(self, object_mood_modifiers, object_negative_modifiers, object_positive_modifiers):
        new_mood_modifiers = {}
        new_negative_modifiers = object_negative_modifiers
        new_positive_modifiers = object_positive_modifiers
        for (mood, modifiers) in object_mood_modifiers.items():
            new_mood_modifiers[mood] = modifiers
        for (mood, modifiers) in self.mood_modifiers.items():
            old_modifiers = new_mood_modifiers.get(mood, (0, 1))
            new_mood_modifiers[mood] = (old_modifiers[0] + modifiers.add_modifier, old_modifiers[1]*modifiers.multiply_modifier)
        new_modifiers = self.get_negative_modifiers()
        new_negative_modifiers = (new_negative_modifiers[0] + new_modifiers[0], new_negative_modifiers[1]*new_modifiers[1])
        new_modifiers = self.get_positive_modifiers()
        new_positive_modifiers = (new_positive_modifiers[0] + new_modifiers[0], new_positive_modifiers[1]*new_modifiers[1])
        return (new_mood_modifiers, new_negative_modifiers, new_positive_modifiers)

    def get_mood_modifiers(self, mood):
        mood_mods = self.mood_modifiers.get(mood)
        if mood_mods is not None:
            return (mood_mods.add_modifier, mood_mods.multiply_modifier)
        return self.DEFAULT_MODIFIERS

    def get_negative_modifiers(self):
        if self.negative_modifiers is not None:
            return (self.negative_modifiers.add_modifier, self.negative_modifiers.multiply_modifier)
        return self.DEFAULT_MODIFIERS

    def get_positive_modifiers(self):
        if self.positive_modifiers is not None:
            return (self.positive_modifiers.add_modifier, self.positive_modifiers.multiply_modifier)
        return self.DEFAULT_MODIFIERS

class TunableMoodDescriptionTraitOverride(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(trait=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), allow_none=True), descriptions=TunableList(description="""
                Description for the UI tooltip, per intensity.
                """, tunable=TunableLocalizedString()), **kwargs)

class Mood(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.MOOD)):
    INSTANCE_TUNABLES = {'mood_asm_param': OptionalTunable(description="""
            If set, then this mood will specify an asm parameter to affect
            animations. If not set, then the ASM parameter will be determined by
            the second most prevalent mood.
            """, tunable=Tunable(description="""
                The ASM parameter for Sim's mood, if not set, will use 'xxx'
                from instance name pattern with 'mood_xxx'.
                """, tunable_type=str, default='', source_query=SourceQueries.SwingEnumNamePattern.format('mood')), enabled_name='Specify', disabled_name='Determined_By_Other_Moods'), 'intensity_thresholds': TunableList(description="""
            List of thresholds at which the intensity of this mood levels up.
            If empty, this mood has a single threshold and all mood tuning lists should
            have a single item in them.
            For each threshold added, you may add a new item to the Buffs, Mood Names,
            Portrait Pose Indexes and Portrait Frames lists.
            """, tunable=int), 'buffs': TunableList(description="""
            A list of buffs that will be added while this mood is the active mood
            on a Sim. 
            The first item is applied for the initial intensity, and each
            subsequent item replaces the previous buff as the intensity levels up.
            """, tunable=TunableBuffReference(reload_dependent=True, allow_none=True)), 'mood_names': TunableList(description="""
            A list of localized names of this mood.
            The first item is applied for the initial intensity, and each
            subsequent item replaces the name as the intensity levels up.
            """, tunable=TunableLocalizedString(), export_modes=(ExportModes.ServerXML, ExportModes.ClientBinary)), 'portrait_pose_indexes': TunableList(description="""
            A list of the indexes of the pose passed to thumbnail generation on the
            client to pose the Sim portrait when they have this mood.
            You can find the list of poses in tuning
            (Client_ThumnailPoses)
            The first item is applied for the initial intensity, and each
            subsequent item replaces the pose as the intensity levels up.
            """, tunable=Tunable(tunable_type=int, default=0), export_modes=(ExportModes.ClientBinary,)), 'portrait_frames': TunableList(description="""
            A list of the frame labels (NOT numbers!) from the UI .fla file that the
            portrait should be set to when this mood is active. Determines
            background color, font color, etc.
            The first item is applied for the initial intensity, and each
            subsequent item replaces the pose as the intensity levels up.
            """, tunable=Tunable(tunable_type=str, default=''), export_modes=(ExportModes.ClientBinary,)), 'environment_scoring_commodity': TunableReference(description="""
            Defines the ranges and corresponding buffs to apply for this
            mood's environmental contribution.
            
            Be sure to tune min, max, and the different states. The
            convergence value is what will remove the buff. Suggested to be
            0.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',)), 'descriptions': TunableList(description="""
            Description for the UI tooltip, per intensity.
            """, tunable=TunableLocalizedString(), export_modes=(ExportModes.ClientBinary,)), 'icons': TunableList(description="""
            Icon for the UI tooltip, per intensity.
            """, tunable=TunableResourceKey(None, resource_types=sims4.resources.CompoundTypes.IMAGE), export_modes=(ExportModes.ClientBinary,)), 'descriptions_age_override': TunableMapping(description="""
            Mapping of age to descriptions text for mood.  If age does not
            exist in mapping will use default description text.
            """, key_type=TunableEnumEntry(sim_info_types.Age, sim_info_types.Age.CHILD), value_type=TunableList(description="""
                Description for the UI tooltip, per intensity.
                """, tunable=TunableLocalizedString()), key_name='Age', value_name='description_text', tuple_name='DescriptionsAgeOverrideMappingTuple', export_modes=(ExportModes.ClientBinary,)), 'descriptions_trait_override': TunableMoodDescriptionTraitOverride(description="""
            Trait override for mood descriptions.  If a Sim has this trait
            and there is not a valid age override for the Sim, this
            description text will be used.
            """, export_modes=(ExportModes.ClientBinary,)), 'audio_stings_on_add': TunableList(description="""
            The audio to play when a mood or it's intensity changes. Tune one
            for each intensity on the mood
            """, tunable=TunableResourceKey(description="""
                The sound to play.
                """, default=None, resource_types=(sims4.resources.Types.PROPX,), export_modes=ExportModes.ClientBinary)), 'mood_colors': TunableList(description="""
            A list of the colors displayed on the steel series mouse when the
            active Sim has this mood.  The first item is applied for the
            initial intensity, and each  subsequent item replaces the color as
            the intensity levels up.
            """, tunable=TunableVector3(description="""
                Color.
                """, default=sims4.math.Vector3.ZERO(), export_modes=ExportModes.ClientBinary)), 'mood_frequencies': TunableList(description="""
            A list of the flash frequencies on the steel series mouse when the
            active Sim has this mood.   The first item is applied for the
            initial intensity, and each  subsequent item replaces the value as
            the intensity levels up.  0 => solid color, otherwise, value =>
            value hertz.
            """, tunable=Tunable(tunable_type=float, default=0.0, description="""
                Hertz.
                """, export_modes=ExportModes.ClientBinary)), 'buff_polarity': TunableEnumEntry(description="""
            Setting the polarity will determine how up/down arrows
            appear for any buff that provides this mood.
            """, tunable_type=BuffPolarity, default=BuffPolarity.NEUTRAL, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'is_changeable': Tunable(description="""
            If this is checked, any buff with this mood will change to
            the highest current mood of the same polarity.  If there is no mood
            with the same polarity it will default to use this mood type
            """, tunable_type=bool, default=False), 'mood_text_color': OptionalTunable(description="""
            The color to use for text representative of this mood in applicable
            UIs. Ask a GPE if you are unsure what this applies to. 
            """, tunable=TunableColor.TunableColorRGBA(), disabled_name='No_Particular_Color', export_modes=(ExportModes.ClientBinary,)), 'base_color': TunableColor.TunableColorRGBA(description="""
            The base color for the ghost shader.
            """, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'edge_color': TunableColor.TunableColorRGBA(description="""
            The edge color for the ghost shader.
            """, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'noise_texture': TunableResourceKey(description="""
            Optional texture used to apply noise effects to the ghost.
            """, resource_types=(Types.DDS,), default=None, allow_none=True, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_desaturation': TunableRange(description="""
            0 - 1. Controls the amount of color retained by objects behind the ghost.
            0 = all color retained, 1 = no color retained.
            """, tunable_type=float, default=0.0, minimum=0.0, maximum=1.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_opacity_offset': Tunable(description="""
            Controls the ghost's opacity.  Higher value = more opacity.
            """, tunable_type=float, default=0.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_lens_distortion': Tunable(description="""
            Controls lens distortion effect on the ghost.
            0 = no effect, higher value = more distortion
            """, tunable_type=float, default=0.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_noise_distortion': Tunable(description="""
            Controls the amount of distortion obtained from the noise texture.
            0 = no effect, Higher value = more distortion
            """, tunable_type=float, default=0.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_noise_scale_x': Tunable(description="""
            Scales the input from the noise texture horizontally.
            """, tunable_type=float, default=1.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_noise_scale_y': Tunable(description="""
            Scales the input from the noise texture vertically.
            """, tunable_type=float, default=1.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_noise_scroll_y': Tunable(description="""
            Controls the rate at which the input from the noise texture scrolls vertically.
            0 = no scrolling, Negative value = scrolls up, Positive value = scrolls down.
            """, tunable_type=float, default=0.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'filter_param_noise_jumpiness': Tunable(description="""
            Controls the rate at which the input from the noise texture jumps around at random.
            0 = no jumpiness, Higher value = more jumpiness
            """, tunable_type=float, default=0.0, tuning_group=GroupNames.GHOSTS, export_modes=ExportModes.ClientBinary), 'whim_set': OptionalTunable(description="""
            If enabled then this mood will offer a whim set to the Sim when it
            is active.
            """, tunable=TunableReference(description="""
                A whim set that is active when this mood is active.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('ObjectivelessWhimSet',))), 'thumbnail_vfx_list': TunableList(description="""
            List of effects that will be rendered for a Robot Sims thumbnail
            for this mood.
            """, tunable=TunableTuple(description="""
                The name of the effect to play and the joint name it should be
                attached to.
                """, effect_name=Tunable(description="""
                    The name of the effect to play.
                    """, tunable_type=str, default=''), joint_name=Tunable(description="""
                    The joint name this effect is attached to.
                    """, tunable_type=str, default=''), export_class_name='MoodVFXInfoTuple'), tuning_group=GroupNames.ROBOTS, export_modes=ExportModes.ClientBinary), 'colored_ghost_list': TunableList(description="""
            List of colored ghost tuning for this mood.
            Client will go through this list and find the first trait in this list the ghost equipped,
            then use that entry to apply the special ghost color settings.
            """, tunable=TunableTuple(trait=TunableReference(description="""
                    The ghost having this trait will have their special color settings.
                    """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), color_saturation=TunableRange(description="""
                    Color saturation for ghost. Ranged from 0~10, 0: mono, 10:colored
                    """, tunable_type=float, default=0.0, minimum=0.0, maximum=10.0), edge_color_brightness=TunableRange(description="""
                    Edge color brightness. Ranged from 0~10.
                    """, tunable_type=float, default=0.0, minimum=0.0, maximum=10.0), export_class_name='TraitColoredGhostTuple'), export_modes=(ExportModes.ClientBinary,))}
    _asm_param_name = None
    excluding_traits = None

    @classmethod
    def _tuning_loaded_callback(cls):
        cls._asm_param_name = cls.mood_asm_param
        if cls._asm_param_name is not None:
            if not cls._asm_param_name:
                name_list = cls.__name__.split('_', 1)
                if len(name_list) <= 1:
                    logger.error("Mood {} has an invalid name for asm parameter, please either set 'mood_asm_param' or change the tuning file name to match the format 'mood_xxx'.", cls.__name__)
                cls._asm_param_name = name_list[1]
            cls._asm_param_name = cls._asm_param_name.lower()
        for buff_ref in cls.buffs:
            my_buff = buff_ref.buff_type
            if my_buff is not None:
                if my_buff.mood_type is not None:
                    logger.error('Mood {} will apply a buff ({}) that affects mood. This can cause mood calculation errors. Please select a different buff or remove the mood change.', cls.__name__, my_buff.mood_type.__name__)
                my_buff.is_mood_buff = True
        prev_threshold = 0
        for threshold in cls.intensity_thresholds:
            if threshold <= prev_threshold:
                logger.error('Mood {} has Intensity Thresholds in non-ascending order.')
                break
            prev_threshold = threshold

    @classmethod
    def _verify_tuning_callback(cls):
        num_thresholds = len(cls.intensity_thresholds) + 1
        if len(cls.buffs) != num_thresholds:
            logger.error('Mood {} does not have the correct number of Buffs tuned. It has {} thresholds, but {} buffs.', cls.__name__, num_thresholds, len(cls.buffs))
        if len(cls.mood_names) != num_thresholds:
            logger.error('Mood {} does not have the correct number of Mood Names tuned. It has {} thresholds, but {} names.', cls.__name__, num_thresholds, len(cls.mood_names))
        if len(cls.portrait_pose_indexes) != num_thresholds:
            logger.error('Mood {} does not have the correct number of Portrait Pose Indexes tuned. It has {} thresholds, but {} poses.', cls.__name__, num_thresholds, len(cls.portrait_pose_indexes))
        if len(cls.portrait_frames) != num_thresholds:
            logger.error('Mood {} does not have the correct number of Portrait Frames tuned. It has {} thresholds, but {} frames.', cls.__name__, num_thresholds, len(cls.portrait_frames))
        for (age, descriptions) in cls.descriptions_age_override.items():
            if len(descriptions) != num_thresholds:
                logger.error('Mood {} does not have the correct number of descriptions age override tuned. For age:({}) It has {} thresholds, but {} descriptions.', cls.__name__, age, num_thresholds, len(descriptions))
        if cls.descriptions_trait_override.trait is not None and len(cls.descriptions_trait_override.descriptions) != num_thresholds:
            logger.error('Mood {} does not have the correct number of trait override descriptions tuned. For trait:({}) It has {} thresholds, but {} descriptions.', cls.__name__, cls.descriptions_trait_override.trait.__name__, num_thresholds, len(cls.descriptions_trait_override.descriptions))

    @classproperty
    def asm_param_name(cls):
        return cls._asm_param_name

