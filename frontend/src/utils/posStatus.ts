import type { SyncStatus } from '@/types/articles'

// drift: a change made by hand in the POS (edit or deletion), to avoid (stands out)
// failure: a call of the dashboard to the POS that failed
export type PosStatusKind = 'drift' | 'failure'

type PosStatusDisplay = {
  label: string
  kind: PosStatusKind
  icon: string
}

// Display of the statuses that need attention: nothing is shown for "synced"
export const POS_STATUS_DISPLAY: Record<Exclude<SyncStatus, 'synced'>, PosStatusDisplay> = {
  not_created: {
    label: 'Échec de création',
    kind: 'failure',
    icon: 'oi-ban',
  },
  out_of_sync: {
    label: 'Échec de mise à jour',
    kind: 'failure',
    icon: 'oi-history',
  },
  drifted: {
    label: 'Modifié dans la caisse',
    kind: 'drift',
    icon: 'oi-user-edit',
  },
  deleted: {
    label: 'Supprimé dans la caisse',
    kind: 'drift',
    icon: 'oi-trash',
  },
}

export const getPosStatusDisplay = (status: SyncStatus | undefined): PosStatusDisplay | null =>
  status && status !== 'synced' ? POS_STATUS_DISPLAY[status] : null
