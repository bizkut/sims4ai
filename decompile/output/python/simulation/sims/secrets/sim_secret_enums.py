# Decompiled with unpyc3
import enum

class SecretSeverity(enum.Int):
    MINOR = 1
    MEDIUM = 2
    MAJOR = 3

class SecretStatus(enum.Int):
    INVALID = 0
    SECRET = 1
    REVEALED = 2
    BURIED = 3
    EXPIRED = 4

class RelationshipSecretStatus(enum.Int):
    INVALID = 0
    DISCOVERED = 1
    PROMISED_TO_KEEP = 2
    BLACKMAILED = 3
    PRE_BLACKMAILED = 4
    UNDISCOVERED = 5

class SecretCostType(enum.Int):
    INVALID = 0
    BROKER_BUY = 1
    BROKER_SELL = 2
    BROKER_BURY = 3
    BLACKMAIL_EXTORTION = 4

class SecretNotebookEntryType(enum.Int):
    NONE = 0
    MY_SECRET = 1
    MY_SCANDAL = 2
    OTHERS_SECRET = 3
    OTHERS_SCANDAL = 4

class ScandalSecretMessageType(enum.Int, export=False):
    ADD = 0
    REMOVE = 1
    UPDATE = 2

class ScandalSecretOwnership(enum.Int, export=False):
    MY_SECRET = 0
    OTHERS_SECRET = 1

