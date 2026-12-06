import type { Article, ArticleDetails } from '@/types/articles'

// Selection (Sélectionnés tab): kept in the browser, never saved
export interface LabelSelectionItem {
  article: Article
  quantity: number
}

export type LabelFormat = 'small' | 'large'

// Label frozen by the backend when generating: it does not follow later article changes
export interface Label {
  article_id: string
  name: string
  price: number
  details: ArticleDetails
}

export interface LabelSheet {
  label_format: LabelFormat
  labels: Label[]
}

// Sheets generated together by one click on "Générer"
export interface LabelBatch {
  id: string
  store_id: string
  store_name: string
  created_at: string
  sheets: LabelSheet[]
}

export type LabelExclusionReason = 'article_not_found' | 'category_not_found'

export interface LabelExclusion {
  article_id: string
  // Null when the article itself was not found
  article_name: string | null
  reason: LabelExclusionReason
}

export interface LabelBatchResult {
  batch: LabelBatch
  excluded: LabelExclusion[]
}
