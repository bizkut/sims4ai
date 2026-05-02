# Decompiled with unpyc3
from objects import PaintingState, PuzzleState
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableVariant, TunableTuple, TunableResourceKey, OptionalTunable, TunableRange, Tunable, TunableFactory
import sims4.resources

class _DontUsePaintingTextureField(TunableFactory):

    @staticmethod
    def factory(setter_function):
        return setter_function(None)

    FACTORY_TYPE = factory

class _ClearTexture(TunableFactory):

    @staticmethod
    def factory(setter_function):
        return setter_function(0)

    FACTORY_TYPE = factory

class _SetTexture(TunableFactory):

    @staticmethod
    def factory(setter_function, texture_key=None):
        return setter_function(texture_key.instance)

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(texture_key=TunableResourceKey(description="""
                The resource key that we want to switch the painting state to.
                """, resource_types=[sims4.resources.Types.TGA], default=None), **kwargs)

class ChangePaintingState(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'texture_id': TunableVariant(description="""
            Modify the texture id in some way.
            """, set_texture=_SetTexture(), clear_texture=_ClearTexture()), 'reveal_level': OptionalTunable(description="""
            If enabled then we will change the reveal level of the painting
            state.
            """, tunable=TunableRange(description="""
                The reveal level that we will change the painting state to.
                """, tunable_type=int, default=PaintingState.REVEAL_LEVEL_MIN, minimum=PaintingState.REVEAL_LEVEL_MIN, maximum=PuzzleState.REVEAL_LEVEL_MAX)), 'state_texture_id': TunableVariant(description="""
            Change the state texture id in some way.  This is the
            texture that will be revealed when being revealed as a mural.
            """, set_texture=_SetTexture(), clear_texture=_ClearTexture(), dont_use=_DontUsePaintingTextureField()), 'overlay_texture_id': TunableVariant(description="""
            Change the overlay texture id in some way.  This is the
            texture that we want to use as the overlay on this picture
            """, set_texture=_SetTexture(), clear_texture=_ClearTexture(), dont_use=_DontUsePaintingTextureField()), 'reveal_texture_id': TunableVariant(description="""
            Change the reveal texture id in some way.  This is the
            texture that we will use as a map to reveal the painting/puzzle being
            created.
            """, set_texture=_SetTexture(), clear_texture=_ClearTexture(), dont_use=_DontUsePaintingTextureField()), 'use_for_puzzle': OptionalTunable(description="""
            Treat this state change as one for puzzles.
            """, enabled_name='reveal_texture_id_B', tunable=TunableVariant(description="""
                Change the secondary reveal texture id in some way.  This is the
                texture that we will use as a map to reveal the puzzle being
                created.
                """, set_texture=_SetTexture(), clear_texture=_ClearTexture(), dont_use=_DontUsePaintingTextureField()))}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = target

    def start(self, *_, **__):
        painting_state = self.target.canvas_component.painting_state
        if painting_state is None:
            if self.use_for_puzzle is not None:
                painting_state = PuzzleState(0)
            else:
                painting_state = PaintingState(0)
        if self.texture_id is not None:
            painting_state = self.texture_id(painting_state.set_texture_id)
        if self.reveal_level is not None:
            painting_state = painting_state.get_at_level(self.reveal_level)
        if self.state_texture_id is not None:
            painting_state = self.state_texture_id(painting_state.set_stage_texture_id)
        if self.overlay_texture_id is not None:
            painting_state = self.overlay_texture_id(painting_state.set_overlay_texture_id)
        if self.reveal_texture_id is not None:
            painting_state = self.reveal_texture_id(painting_state.set_reveal_texture_id)
        if self.use_for_puzzle is not None:
            painting_state = self.use_for_puzzle(painting_state.set_reveal_texture_id_b)
        self.target.canvas_component.painting_state = painting_state

    def stop(self, *_, **__):
        pass

