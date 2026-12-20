from enum import StrEnum


class SyncStatus(StrEnum):
    SYNCED = "synced"
    OUT_OF_SYNC = "out_of_sync"
    NOT_CREATED = "not_created"
    # Changed by hand in the tool: it no longer has the values of the app
    DRIFTED = "drifted"
    # Deleted by hand in the tool: it no longer has the article
    DELETED = "deleted"
