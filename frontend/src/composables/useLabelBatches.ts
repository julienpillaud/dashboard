import { ref } from 'vue'

import api from '@/services/api'
import type {
  LabelBatch,
  LabelBatchResult,
  LabelExclusionReason,
  LabelSelectionItem,
} from '@/types/labels'
import type { Store } from '@/types/stores'

// Article left out by the last generation, ready to display
export interface ExcludedArticle {
  name: string
  reason: LabelExclusionReason
}

export function useLabelBatches() {
  // Newest first, shared by every user
  const batches = ref<LabelBatch[]>([])
  const generating = ref(false)
  // Left out by the last generation (not saved by the backend)
  const excluded = ref<ExcludedArticle[]>([])
  const excludedStoreName = ref('')

  const fetchBatches = async () => {
    const response = await api.get('/label-batches')
    batches.value = response.data
  }

  const generate = async (items: LabelSelectionItem[], store: Store) => {
    generating.value = true
    try {
      const response = await api.post<LabelBatchResult>('/label-batches', {
        store_id: store.id,
        items: items.map((item) => ({ article_id: item.article.id, quantity: item.quantity })),
      })
      // An article that no longer exists has no name in the response: take it from the selection
      const names = new Map(items.map((item) => [item.article.id, item.article.name]))
      excluded.value = response.data.excluded.map((exclusion) => ({
        name: exclusion.article_name ?? names.get(exclusion.article_id) ?? exclusion.article_id,
        reason: exclusion.reason,
      }))
      excludedStoreName.value = store.name
    } finally {
      generating.value = false
    }
  }

  return { batches, generating, excluded, excludedStoreName, fetchBatches, generate }
}
