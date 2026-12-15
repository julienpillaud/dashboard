import type { PosStatus } from '@/types/articles'

type PosStatusDisplay = { label: string; severity: 'danger' | 'warn'; description: string }

// Display of the statuses that need attention: nothing is shown for "synced"
export const POS_STATUS_DISPLAY: Record<Exclude<PosStatus, 'synced'>, PosStatusDisplay> = {
  not_created: {
    label: 'Absent de la caisse',
    severity: 'danger',
    description: "La création dans la caisse a échoué : l'article n'y est pas vendable",
  },
  out_of_sync: {
    label: 'Échec de mise à jour',
    severity: 'warn',
    description: 'La dernière modification n’a pas été envoyée : la caisse a les anciennes valeurs',
  },
}

export const getPosStatusDisplay = (status: PosStatus | undefined): PosStatusDisplay | null =>
  status && status !== 'synced' ? POS_STATUS_DISPLAY[status] : null
