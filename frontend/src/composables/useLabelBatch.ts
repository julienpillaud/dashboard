import { computed, ref } from 'vue'

import type { Article } from '@/types/articles'
import type { LabelBatchItem } from '@/types/labels'

// Module-level state: shared by every component and kept while navigating in the app.
// Temporary in-memory storage: it will be replaced by the backend API,
// without changing what this composable returns.
const batch = ref(new Map<string, LabelBatchItem>())

export function useLabelBatch() {
  // Items in the order they were added
  const items = computed(() => [...batch.value.values()])

  const labelsCount = computed(() => items.value.reduce((sum, item) => sum + item.quantity, 0))

  const getQuantity = (articleId: string) => batch.value.get(articleId)?.quantity ?? 0

  // A quantity of 0 removes the article from the batch
  const setQuantity = (article: Article, quantity: number) => {
    if (quantity > 0) {
      batch.value.set(article.id, { article, quantity })
    } else {
      batch.value.delete(article.id)
    }
  }

  const clear = () => {
    batch.value.clear()
  }

  return { items, labelsCount, getQuantity, setQuantity, clear }
}
