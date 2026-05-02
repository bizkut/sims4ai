# Decompiled with unpyc3
from sims4.tuning.tunable import TunableSimMinute

class AutonomyModesTuning:
    LOCKOUT_TIME = TunableSimMinute(description="""
        Number of sim minutes to lockout a failed interaction push or routing failure.
        """, default=240)

