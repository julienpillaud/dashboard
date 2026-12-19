<script setup lang="ts">
import Button from 'openvue/button'
import Drawer from 'openvue/drawer'
import Tag from 'openvue/tag'
import { useToast } from 'openvue/usetoast'
import { ref } from 'vue'

import CategoryTag from '@/components/CategoryTag.vue'
import InfoCard from '@/components/InfoCard.vue'
import StoreCard from '@/components/StoreCard.vue'
import api from '@/services/api'
import type { OrphanArticle } from '@/types/orphans'
import { formatDateTime } from '@/utils/format'

// Side panel of the anomalies tab: an article created by hand in the POS of a store
const props = defineProps<{
  visible: boolean
  orphan: OrphanArticle | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  deleted: []
}>()

// Pastel red: the action stays visible without being loud
const DELETE_BUTTON_TOKENS = {
  colorScheme: {
    light: {
      root: {
        danger: {
          background: '{red.200}',
          hoverBackground: '{red.300}',
          activeBackground: '{red.300}',
          borderColor: '{red.200}',
          hoverBorderColor: '{red.300}',
          activeBorderColor: '{red.300}',
          color: '{red.700}',
          hoverColor: '{red.700}',
          activeColor: '{red.700}',
        },
      },
    },
  },
}

// Small enough to fit on the line of the other cards' values
const STOCK_TAG_TOKENS = {
  root: {
    fontSize: '0.75rem',
    padding: '0.0625rem 0.5rem',
    borderRadius: '4px',
  },
}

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
    class="w-full! max-w-xl!"
    @update:visible="emit('update:visible', $event)"
  >
    <div v-if="orphan" class="flex flex-col gap-4">
      <CategoryTag :category="orphan.category" class="self-start" />

      <StoreCard :storeName="orphan.store_name" :price="orphan.price">
        <div class="grid grid-cols-3 gap-1.5">
          <InfoCard icon="oi-calendar" label="Créé le">
            {{ formatDateTime(orphan.created_at) }}
          </InfoCard>
          <InfoCard icon="oi-box" label="Stock">
            <Tag
              v-if="orphan.stock_quantity !== null"
              :value="orphan.stock_quantity"
              :severity="orphan.stock_quantity > 0 ? 'success' : 'danger'"
              :dt="STOCK_TAG_TOKENS"
              class="min-w-10"
            />
            <span v-else class="font-normal text-slate-300">—</span>
          </InfoCard>
          <InfoCard icon="oi-barcode" label="Code-barres">
            <span v-if="orphan.barcode" class="font-mono text-xs tracking-wide">
              {{ orphan.barcode }}
            </span>
            <span v-else class="font-normal text-slate-300">—</span>
          </InfoCard>
        </div>
      </StoreCard>

      <Button
        label="Supprimer de la caisse"
        icon="oi oi-trash"
        severity="danger"
        :dt="DELETE_BUTTON_TOKENS"
        :loading="deleting"
        class="self-start"
        @click="deleteOrphan"
      />
    </div>
  </Drawer>
</template>
