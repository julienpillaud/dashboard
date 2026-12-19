import { useToast } from 'openvue/usetoast'
import { ref } from 'vue'

import api from '@/services/api'
import type { Store } from '@/types/stores'

// Module-level state, fetched once for the whole app: the article form is recreated
// on each opening and would otherwise start without it every time
const stores = ref<Store[]>([])
// True once the list has been received, so a form never works on an empty list
const loaded = ref(false)
let fetching = false

export function useStores() {
  const toast = useToast()

  const fetchStores = async () => {
    fetching = true
    try {
      const response = await api.get('/stores')
      stores.value = response.data
      loaded.value = true
    } catch (e) {
      // Not marked as loaded: the next component using it tries again
      console.error(e)
      toast.add({
        severity: 'error',
        summary: 'Erreur',
        detail: 'Le chargement des magasins a échoué',
        life: 5000,
      })
    } finally {
      fetching = false
    }
  }

  if (!loaded.value && !fetching) fetchStores()

  return { stores, loaded }
}
