from __future__ import annotations

from apify import Actor
from apify.storages import KeyValueStore

STATE_RECORD_KEY = 'SEEN_RECORDS_V1'


class DeltaStateManager:
    """Persists `recordId -> status` fingerprints in a named Key-Value Store across scheduled runs.

    Checkpoints every `checkpoint_interval` records and on `flush()` so budget-capped or
    time-capped runs resume cleanly on the next schedule without double-billing old records.
    """

    def __init__(
        self,
        *,
        enabled: bool,
        store_name: str = 'ppe-delta-state',
        checkpoint_interval: int = 25,
    ) -> None:
        self.enabled = enabled
        self.store_name = store_name.strip() or 'ppe-delta-state'
        self.checkpoint_interval = max(1, checkpoint_interval)
        self._kvs: KeyValueStore | None = None
        self._seen: dict[str, str] = {}
        self._dirty_count = 0

    async def load(self) -> None:
        """Open the named Key-Value Store and load previously delivered record fingerprints."""
        if not self.enabled:
            return
        self._kvs = await Actor.open_key_value_store(name=self.store_name)
        existing = await self._kvs.get_value(STATE_RECORD_KEY, default_value={})
        if isinstance(existing, dict):
            self._seen = {str(k): str(v) for k, v in existing.items()}
        Actor.log.info(f'Loaded {len(self._seen)} delta fingerprints from KVS "{self.store_name}".')

    def is_new_or_changed(self, record_id: str, status: str) -> bool:
        """Return True if delta mode is off, `record_id` was never emitted, or `status` changed."""
        if not self.enabled:
            return True
        previous_status = self._seen.get(record_id)
        return previous_status is None or previous_status != status

    async def mark_emitted(self, record_id: str, status: str) -> None:
        """Record a successfully emitted & charged item, checkpointing periodically."""
        if not self.enabled:
            return
        self._seen[record_id] = status
        self._dirty_count += 1
        if self._dirty_count >= self.checkpoint_interval:
            await self.flush()

    async def flush(self) -> None:
        """Persist dirty state changes to the named Key-Value Store."""
        if not self.enabled or self._kvs is None or self._dirty_count == 0:
            return
        await self._kvs.set_value(STATE_RECORD_KEY, self._seen)
        Actor.log.info(f'Checkpointed {len(self._seen)} delta fingerprints to KVS "{self.store_name}".')
        self._dirty_count = 0
