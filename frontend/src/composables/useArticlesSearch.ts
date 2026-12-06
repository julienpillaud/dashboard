import type { DataTablePageEvent } from 'openvue/datatable'
import { onMounted, ref } from 'vue'

import api from '@/services/api'
import type { Article } from '@/types/articles'

export const PAGE_SIZE_OPTIONS = [10, 20, 50, 100]
const SEARCH_DELAY = 200

export function useArticlesSearch() {
  const articles = ref<Article[]>([])
  const total = ref(0)
  const loading = ref(false)
  // True once a first response has been received, so an empty result is never shown too early
  const loaded = ref(false)
  const search = ref('')
  const pageSize = ref(20)
  // Index of the first row shown, as the DataTable paginator expects it
  const first = ref(0)

  // Number of the last request: when typing fast, an older response arriving late
  // must not replace the results of the current search
  let lastRequest = 0

  // The current results stay on screen until the new ones arrive, then are replaced at once
  const fetchArticles = async () => {
    const request = ++lastRequest
    loading.value = true
    try {
      const response = await api.get('/articles', {
        params: {
          page: Math.floor(first.value / pageSize.value) + 1,
          size: pageSize.value,
          search: search.value.trim() || undefined,
        },
      })
      if (request !== lastRequest) return
      articles.value = response.data.items
      total.value = response.data.total
      loaded.value = true
    } finally {
      if (request === lastRequest) loading.value = false
    }
  }

  let searchTimeout: ReturnType<typeof setTimeout>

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

  onMounted(fetchArticles)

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
