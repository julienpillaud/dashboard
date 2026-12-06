import { computed, ref, watch } from 'vue'

import type { Article } from '@/types/articles'
import type { LabelSelectionItem } from '@/types/labels'

// Module-level state: shared by every component and kept while navigating in the app.
// Also kept in the sessionStorage, so it survives a reload of the page
// (own to the browser tab, lost when the tab is closed). Never saved in the database.
const STORAGE_KEY = 'labels-selection'

const readStorage = (): LabelSelectionItem[] => {
  try {
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? '[]')
  } catch {
    return []
  }
}

const selection = ref(new Map(readStorage().map((item) => [item.article.id, item])))

watch(
  selection,
  (value) => sessionStorage.setItem(STORAGE_KEY, JSON.stringify([...value.values()])),
  { deep: true },
)

export function useLabelSelection() {
  // Items in the order they were added
  const items = computed(() => [...selection.value.values()])

  const labelsCount = computed(() => items.value.reduce((sum, item) => sum + item.quantity, 0))

  const getQuantity = (articleId: string) => selection.value.get(articleId)?.quantity ?? 0

  // A quantity of 0 removes the article from the selection
  const setQuantity = (article: Article, quantity: number) => {
    if (quantity > 0) {
      selection.value.set(article.id, { article, quantity })
    } else {
      selection.value.delete(article.id)
    }
  }

  const clear = () => {
    selection.value.clear()
  }

  return { items, labelsCount, getQuantity, setQuantity, clear }
}
