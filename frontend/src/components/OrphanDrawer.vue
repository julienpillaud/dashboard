<script setup lang="ts">
import Button from 'openvue/button'
import Drawer from 'openvue/drawer'
import { useToast } from 'openvue/usetoast'
import { ref } from 'vue'

import CategoryTag from '@/components/CategoryTag.vue'
import api from '@/services/api'
import type { OrphanArticle } from '@/types/orphans'
import { formatCurrency } from '@/utils/format'

// Side panel of the anomalies tab: an article created by hand in the POS of a store
const props = defineProps<{
  visible: boolean
  orphan: OrphanArticle | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  deleted: []
}>()

const toast = useToast()
const deleting = ref(false)

const deleteOrphan = async () => {
  const orphan = props.orphan
  if (!orphan) return

  deleting.value = true
  try {
    await api.delete(`/orphans/${orphan.id}`)
    toast.add({
      severity: 'success',
      summary: 'Article supprimé de la caisse',
      detail: orphan.name,
      life: 5000,
    })
    emit('deleted')
  } catch (e) {
    console.error(e)
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: 'La suppression a échoué',
      life: 5000,
    })
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <!-- Same behavior as the panel of the other anomalies -->
  <Drawer
    :visible="visible"
    position="right"
    :modal="false"
    :dismissable="false"
    :header="orphan?.name"
    class="w-xl!"
    @update:visible="emit('update:visible', $event)"
  >
    <div v-if="orphan" class="flex flex-col gap-4">
      <CategoryTag :category="orphan.category" class="self-start" />

      <section
        class="flex items-center justify-between gap-2 border border-slate-200 rounded-md p-3"
      >
        <span class="font-bold">{{ orphan.store_name }}</span>
        <span v-if="orphan.price !== null">{{ formatCurrency(orphan.price) }}</span>
        <span v-else class="italic text-slate-400">Aucun prix</span>
      </section>

      <Button
        label="Supprimer de la caisse"
        icon="oi oi-trash"
        severity="danger"
        :loading="deleting"
        class="self-start"
        @click="deleteOrphan"
      />
    </div>
  </Drawer>
</template>
