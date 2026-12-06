import type { DataTablePageEvent } from 'openvue/datatable'
import { onMounted, ref, watch } from 'vue'

import api from '@/services/api'
import type { Article } from '@/types/articles'

export const PAGE_SIZE_OPTIONS = [10, 20, 50, 100]
const SEARCH_DELAY = 200

// Module-level state: the articles and labels pages show the same list, so they share
// the search, the page and the results, kept while navigating in the app.
// The search and the page are also kept in the sessionStorage, so they survive a reload
// (own to the browser tab, lost when the tab is closed). The results are reloaded from the API.
const STORAGE_KEY = 'articles-search'

type StoredSearch = { search: string; pageSize: number; first: number }

const readStorage = (): Partial<StoredSearch> => {
  try {
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? '{}')
  } catch {
    return {}
  }
}

const stored = readStorage()

const articles = ref<Article[]>([])
const total = ref(0)
const loading = ref(false)
// True once a first response has been received, so an empty result is never shown too early
const loaded = ref(false)
const search = ref(stored.search ?? '')
const pageSize = ref(stored.pageSize ?? 20)
// Index of the first row shown, as the DataTable paginator expects it
const first = ref(stored.first ?? 0)

watch([search, pageSize, first], () => {
  const value: StoredSearch = {
    search: search.value,
    pageSize: pageSize.value,
    first: first.value,
  }
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(value))
})

// Number of the last request: when typing fast, an older response arriving late
// must not replace the results of the current search
let lastRequest = 0
let searchTimeout: ReturnType<typeof setTimeout>

// The current results stay on screen until the new ones arrive, then are replaced at once.
// "background": refresh of results already shown (back on the page), without the loading mask
const fetchArticles = async ({ background = false } = {}) => {
  const request = ++lastRequest
  if (!background) loading.value = true
  try {
    const response = await api.get('/articles', {
      params: {
        page: Math.floor(first.value / pageSize.value) + 1,
        size: pageSize.value,
        search: search.value.trim() || undefined,
      },
    })
    if (request !== lastRequest) return

    // The kept page no longer exists (fewer results since): back to the first one
    if (response.data.items.length === 0 && response.data.total > 0 && first.value > 0) {
      first.value = 0
      await fetchArticles({ background })
      return
    }

    articles.value = response.data.items
    total.value = response.data.total
    loaded.value = true
  } finally {
    if (request === lastRequest) loading.value = false
  }
}

export function useArticlesSearch() {
  const onSearch = () => {
    clearTimeout(searchTimeout)
    searchTimeout = setTimeout(() => {
      first.value = 0
      fetchArticles()
    }, SEARCH_DELAY)
  }

  const clearSearch = () => {
    search.value = ''
    clearTimeout(searchTimeout)
    first.value = 0
    fetchArticles()
  }

  const onPageChange = (event: DataTablePageEvent) => {
    pageSize.value = event.rows
    first.value = event.first
    fetchArticles()
  }

  // Results already loaded (coming from the other page): shown at once, refreshed silently
  onMounted(() => fetchArticles({ background: loaded.value }))

  return {
    articles,
    total,
    loading,
    loaded,
    search,
    pageSize,
    first,
    fetchArticles,
    onSearch,
    clearSearch,
    onPageChange,
  }
}
