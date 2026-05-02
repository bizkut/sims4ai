# Decompiled with unpyc3
import collections
from crafting.recipe import Recipe
from event_testing.tests import TunableTestSet
from interactions import ParticipantTypeSim
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.instances import TunedInstanceMetaclass, HashedTunedInstanceMetaclass, TuningClassMixin
from sims4.tuning.tunable import TunableResourceKey, TunableRealSecond, TunableList, TunableReference, Tunable, OptionalTunable, TunableEnumEntry, TunableMapping, TunableVariant, TunableTuple
from sims4.utils import blueprintmethod, blueprintproperty
from singletons import EMPTY_SET
from statistics.skill_tests import SkillRangeTest
import services
import sims4.log
import sims4.resources
logger = sims4.log.Logger('Music')

class VocalTrack(TuningClassMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.RECIPE)):
    INSTANCE_TUNABLES = {'vocal_clip': TunableResourceKey(description="""
            The propx file of the vox to play.
            """, default=None, resource_types=(sims4.resources.Types.PROPX,)), 'tests': TunableTestSet(description="""
            Tests to verify if this song is available for the Sim to play.
            """)}

class MusicTrack(TuningClassMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.RECIPE)):
    INSTANCE_TUNABLES = {'music_clip': OptionalTunable(description="""
            If enabled, the music clip for music interactions. If disabled,
            make sure you have vocals tuned.
            """, tunable=TunableResourceKey(description="""
                The propx file of the music clip to play.
                """, needs_tuning=False, resource_types=(sims4.resources.Types.PROPX,))), 'length': TunableRealSecond(description="""
            The length of the clip in real seconds.  This should be a part of
            the propx's file name.
            """, needs_tuning=False, default=30, minimum=0), 'buffer': TunableRealSecond(description="""
            A buffer added to the track length.  This is used to prevent the
            audio from stopping before it's finished.
            """, needs_tuning=False, default=0), 'check_for_unlock': Tunable(description="""
            Whether or not to check the Sim's Unlock Component to determine if
            they can play the song.  Currently, only clips that are meant to be
            unlocked by the Write Song interaction should have this set to true.
            """, needs_tuning=False, tunable_type=bool, default=False), 'music_track_name': OptionalTunable(description="""
            If the clip is of a song, this is its name. The name is shown in the
            Pie Menu when picking specific songs to play.
            
            If the clip isn't a song, like clips used for the Practice or Write
            Song interactions, this does not need to be tuned.
            """, tunable=TunableLocalizedStringFactory(description="""
                The track's name.
                """), enabled_by_default=True), 'tests': TunableTestSet(description="""
            Tests to verify if this song is available for the Sim to play.
            """), 'moods': TunableList(description="""
            A list of moods that will be used to determine which song a Sim will
            play autonomously.  If a Sim doesn't know any songs that their
            current mood, they'll play anything.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.MOOD)), needs_tuning=True), 'vocals': TunableMapping(description="""
            A mapping of participants and their potential vocal tracks. Each
            participant that has a vocal track that tests successfully will
            sing when the music starts.
            
            Note: The interaction's resolver will be passed into the vocal
            track tests, so use the same participant in those tests.
            """, key_name='participant', value_name='vocal_tracks', key_type=TunableEnumEntry(description="""
                The participant who should sing vocals when the music starts.
                """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.Actor), value_type=TunableList(description="""
                If this music track has vocals, add them here.  The first track that
                passes its test will be used.  If no tracks pass their test, none
                will be used.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RECIPE), class_restrictions='VocalTrack')))}

    @blueprintmethod
    def _verify_tuning_callback(self):
        if self.music_clip is None and not self.vocals:
            logger.error('{} does not have music or vocals tuned.', self, owner='rmccord')

    @blueprintproperty
    def tuning_tags(self):
        return EMPTY_SET

class MusicStyle(TuningClassMixin, metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.RECIPE)):
    INSTANCE_TUNABLES = {'music_tracks': TunableList(TunableReference(description="""
            A particular music track to use as part of this
            style.
            """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE), pack_safe=True, class_restrictions=(MusicTrack,))), 'pie_menu_category': TunableReference(description="""
            The pie menu category for this music style.
            This can be used to break styles up into genres.
            """, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY), allow_none=True)}
    style_to_skill_to_tracks = collections.defaultdict(lambda : collections.defaultdict(lambda : collections.defaultdict(set)))

    @blueprintmethod
    def _tuning_loaded_callback(self):
        services.get_instance_manager(sims4.resources.Types.RECIPE).add_on_load_complete(self._set_up_dictionaries)

    @blueprintmethod
    def _set_up_dictionaries(self, _):
        for track in self.music_tracks:
            if not track.tests:
                logger.error('{} has no tuned test groups. This makes it hard to optimize music track choosing. Please tune at least one test group and one skill test in every test group.', self, owner='rmccord')
            skill_dict = self.style_to_skill_to_tracks[self]
            for test_group in track.tests:
                has_skill_test = False
                for test in test_group:
                    if not isinstance(test, SkillRangeTest):
                        continue
                    has_skill_test = True
                    for level in range(test.skill_range_min, test.skill_range_max + 1):
                        skill_dict[test.skill][level].add(track)
                if not has_skill_test:
                    logger.error('{} has no tuned skill test in one of its test groups. This makes it hard to optimize music track choosing. Please tune at least one skill test in every test group.', self, owner='rmccord')

class MusicRecipe(Recipe):
    MUSIC_STYLE_SINGLE = 0
    MUSIC_STYLE_AFFORDANCE_MAP = 1
    INSTANCE_TUNABLES = {'music_track_unlocks': TunableList(description="""
            The music tracks that will be unlocked when the crafting process is
            complete.
            """, tunable=TunableReference(description="""
                The music track that will be unlocked when the crafting process
                is complete.
                """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE), class_restrictions=('MusicTrack',))), 'music_style_while_crafting': TunableVariant(description="""
            Tuning that decides which music style to play while crafting this
            recipe.
            """, single_music_style=TunableTuple(description="""
                A single music style to use while crafting.
                """, music_style=TunableReference(description="""
                    Which music style the Sim will pull tracks from while writing
                    the song.
                    """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE), class_restrictions=('MusicStyle',)), locked_args={'variant_music_type': MUSIC_STYLE_SINGLE}), affordance_to_style_mapping=TunableTuple(description="""
                A mapping from affordance to music style, so that we can craft
                this recipe on multiple instruments. the affordances in this
                list should be some part of the phases of the recipe, so they
                can pull from this list.
                """, mapping=TunableMapping(description="""
                    A mapping from affordance to music style, so that we can craft
                    this recipe on multiple instruments. the affordances in this
                    list should be some part of the phases of the recipe, so they
                    can pull from this list.
                    """, key_type=TunableReference(description="""
                        The affordance used to craft this recipe.
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('PlayAudioCraftingPhaseStagingSuperInteraction',)), value_type=TunableReference(description="""
                        Which music style the Sim will pull tracks from while writing
                        the song.
                        """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE), class_restrictions=('MusicStyle',)), key_name='affordance', value_name='music_style'), locked_args={'variant_music_type': MUSIC_STYLE_AFFORDANCE_MAP}), default='single_music_style')}

    @blueprintmethod
    def get_crafting_music_style(self, affordance=None):
        if self.music_style_while_crafting.variant_music_type == MusicRecipe.MUSIC_STYLE_SINGLE:
            return self.music_style_while_crafting.music_style
        elif self.music_style_while_crafting.variant_music_type == MusicRecipe.MUSIC_STYLE_AFFORDANCE_MAP and affordance is not None:
            return self.music_style_while_crafting.mapping.get(affordance, None)
        else:
            return

