import { ref } from 'vue'

import api from '@/services/api'
import type { ArticleDetailOption } from '@/types/articles'

// Module-level state, fetched once: every label of a sheet uses it,
// one request per label would be far too many
const colors = ref<ArticleDetailOption[]>([])
const tastes = ref<ArticleDetailOption[]>([])
let fetched = false

const fetchOptions = async () => {
  const [colorsResponse, tastesResponse] = await Promise.all([
    api.get('/articles/colors'),
    api.get('/articles/tastes'),
  ])
  colors.value = colorsResponse.data
  tastes.value = tastesResponse.data
}

const findCode = (options: ArticleDetailOption[], label: string | null) =>
  options.find((option) => option.label === label)?.code

export function useArticleDetailOptions() {
  if (!fetched) {
    fetched = true
    // On failure, the next component using it tries again
    fetchOptions().catch(() => {
      fetched = false
    })
  }

  // Code of the stored value (undefined when unknown), used to pick its rendering
  const getColorCode = (color: string | null) => findCode(colors.value, color)
  const getTasteCode = (taste: string | null) => findCode(tastes.value, taste)

  return { colors, tastes, getColorCode, getTasteCode }
}
