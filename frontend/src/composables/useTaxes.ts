import { useToast } from 'openvue/usetoast'
import { ref } from 'vue'

import api from '@/services/api'
import type { Tax } from '@/types/taxes'

// Module-level state, fetched once for the whole app: the article form is recreated
// on each opening and would otherwise start without it every time
const taxes = ref<Tax[]>([])
// True once the list has been received, so a form never works on an empty list
const loaded = ref(false)
let fetching = false

export function useTaxes() {
  const toast = useToast()

  const fetchTaxes = async () => {
    fetching = true
    try {
      const response = await api.get('/taxes')
      taxes.value = response.data
      loaded.value = true
    } catch (e) {
      // Not marked as loaded: the next component using it tries again
      console.error(e)
      toast.add({
        severity: 'error',
        summary: 'Erreur',
        detail: 'Le chargement des taux de TVA a échoué',
        life: 5000,
      })
    } finally {
      fetching = false
    }
  }

  if (!loaded.value && !fetching) fetchTaxes()

  return { taxes, loaded }
}
