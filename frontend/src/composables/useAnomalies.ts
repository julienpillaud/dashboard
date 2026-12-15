import { useToast } from 'openvue/usetoast'
import { ref } from 'vue'

import api from '@/services/api'
import type { Article } from '@/types/articles'

// Anomalies are rare: one page is enough, no pagination
const MAX_ANOMALIES = 100

// Articles with at least one store that is not synced with the POS
export function useAnomalies() {
  const toast = useToast()
  const anomalies = ref<Article[]>([])
  const total = ref(0)
  const loading = ref(false)
  // True once a first response has been received, so an empty result is never shown too early
  const loaded = ref(false)

  const fetchAnomalies = async () => {
    loading.value = true
    try {
      const response = await api.get('/articles', {
        params: { filter: 'pos_status=anomaly', size: MAX_ANOMALIES },
      })
      anomalies.value = response.data.items
      total.value = response.data.total
      loaded.value = true
    } catch (e) {
      // Keep what was shown before, and tell the user the list may be outdated
      console.error(e)
      toast.add({
        severity: 'error',
        summary: 'Erreur',
        detail: 'Le chargement des anomalies a échoué',
        life: 5000,
      })
    } finally {
      loading.value = false
    }
  }

  return { anomalies, total, loading, loaded, fetchAnomalies }
}
