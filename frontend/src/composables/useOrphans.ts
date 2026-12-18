import { useToast } from 'openvue/usetoast'
import { ref } from 'vue'

import api from '@/services/api'
import type { OrphanArticle } from '@/types/orphans'

// Articles created by hand in a POS, as found by the last synchronization
export function useOrphans() {
  const toast = useToast()
  const orphans = ref<OrphanArticle[]>([])
  const loading = ref(false)
  // True once a first response has been received, so an empty result is never shown too early
  const loaded = ref(false)

  const fetchOrphans = async () => {
    loading.value = true
    try {
      orphans.value = (await api.get('/orphans')).data
      loaded.value = true
    } catch (e) {
      // Keep what was shown before, and tell the user the list may be outdated
      console.error(e)
      toast.add({
        severity: 'error',
        summary: 'Erreur',
        detail: 'Le chargement des articles créés dans la caisse a échoué',
        life: 5000,
      })
    } finally {
      loading.value = false
    }
  }

  return { orphans, loading, loaded, fetchOrphans }
}
