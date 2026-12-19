import { useToast } from 'openvue/usetoast'
import { ref } from 'vue'

import api from '@/services/api'

// Module-level state, fetched once for the whole app: the article form is recreated
// on each opening and would otherwise start without it every time
const origins = ref([])
// True once the list has been received, so a form never works on an empty list
const loaded = ref(false)
let fetching = false

export function useOrigins() {
  const toast = useToast()

  const fetchOrigins = async () => {
    fetching = true
    try {
      const response = await api.get('/origins')
      origins.value = response.data
      loaded.value = true
    } catch (e) {
      // Not marked as loaded: the next component using it tries again
      console.error(e)
      toast.add({
        severity: 'error',
        summary: 'Erreur',
        detail: 'Le chargement des régions a échoué',
        life: 5000,
      })
    } finally {
      fetching = false
    }
  }

  if (!loaded.value && !fetching) fetchOrigins()

  return { origins, loaded }
}
