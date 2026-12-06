<script setup lang="ts">
import axios from 'axios'
import Button from 'openvue/button'
import Column from 'openvue/column'
import DataTable from 'openvue/datatable'
import Message from 'openvue/message'
import ProgressSpinner from 'openvue/progressspinner'
import Select from 'openvue/select'
import { useConfirm } from 'openvue/useconfirm'
import { computed, ref, watch } from 'vue'

import AppNav from '@/components/AppNav.vue'
import AppToolbar from '@/components/AppToolbar.vue'
import { useStores } from '@/composables/useStores'
import api from '@/services/api'
import type { Inventory } from '@/types/inventories'
import { formatCurrency, formatDateTime } from '@/utils/format'
// =============================================================================
// State
// The spinner cycles through 4 colors by default: use the theme color for all of them
const SPINNER_TOKENS = {
  root: {
    colorOne: '{primary.color}',
    colorTwo: '{primary.color}',
    colorThree: '{primary.color}',
    colorFour: '{primary.color}',
  },
}
// Amounts aligned right (header too), with fixed-width digits so they line up in column.
// "text-right!": the theme already sets the alignment of the cells and would win otherwise
const AMOUNT_COLUMN = {
  columnHeaderContent: 'justify-end',
  bodyCell: 'text-right! tabular-nums',
}
const TOTAL_COLUMN = {
  columnHeaderContent: 'justify-end',
  bodyCell: 'text-right! tabular-nums font-bold text-slate-900',
}
// Light grey header row, inside the white card
const TABLE_TOKENS = {
  headerCell: { background: '{slate.50}' },
}
const { stores } = useStores()
const storeId = ref<string>()
const store = computed(() => stores.value.find((value) => value.id === storeId.value))
const confirm = useConfirm()
const inventories = ref<Inventory[]>([])
// True once the list of the selected store has been received, so the empty message never flashes
const loaded = ref(false)
const loading = ref(false)
const creating = ref(false)
const error = ref('')
// =============================================================================
// Functions
// Number of the last request: when switching stores quickly, an older response
// arriving late must not replace the list of the store now selected
let lastRequest = 0

// The current list stays on screen until the new one arrives, then is replaced at once:
// no intermediate empty state when switching stores
const fetchInventories = async () => {
  if (!storeId.value) return

  const request = ++lastRequest
  // Only show the spinner for slow requests to avoid a flash on fast ones
  const loadingTimeout = setTimeout(() => (loading.value = true), 300)
  try {
    const response = await api.get('/inventories', { params: { store_id: storeId.value } })
    if (request !== lastRequest) return
    inventories.value = response.data
    loaded.value = true
  } catch (e) {
    if (request !== lastRequest) return
    console.error(e)
    // Do not leave the list of the previous store under the new one
    inventories.value = []
    error.value = 'Impossible de charger les inventaires'
  } finally {
    clearTimeout(loadingTimeout)
    if (request === lastRequest) loading.value = false
  }
}

const createInventory = async () => {
  if (!storeId.value) return

  creating.value = true
  error.value = ''
  try {
    await api.post('/inventories', null, { params: { store_id: storeId.value } })
    await fetchInventories()
  } catch (e) {
    console.error(e)
    error.value =
      axios.isAxiosError(e) && e.response?.data?.detail
        ? e.response.data.detail
        : "Impossible de créer l'inventaire"
  } finally {
    creating.value = false
  }
}

// Long and not removable from the app: ask first, naming the store to avoid a wrong one
const onCreate = (event: MouseEvent) => {
  confirm.require({
    target: event.currentTarget as HTMLElement,
    message: `Créer un inventaire pour ${store.value?.name} ?`,
    rejectProps: { label: 'Annuler', severity: 'secondary', outlined: true, size: 'small' },
    acceptProps: { label: 'Créer', size: 'small' },
    accept: createInventory,
  })
}

const printInventory = (inventory: Inventory) => {
  const params = new URLSearchParams({ store_id: storeId.value ?? '' })
  window.open(`/api/inventories/${inventory.id}/preview?${params}`, '_blank')
}
// =============================================================================
// Lifecycle
watch(stores, (value) => {
  if (!storeId.value && value.length > 0) {
    storeId.value = value[0]?.id
  }
})

watch(storeId, () => {
  error.value = ''
  fetchInventories()
})
// =============================================================================
</script>

<template>
  <div class="h-screen flex flex-col">
    <AppNav />

    <AppToolbar>
      <template #center>
        <Select
          v-model="storeId"
          :options="stores"
          optionLabel="name"
          optionValue="id"
          placeholder="Magasin"
          class="w-44 text-sm"
        />
      </template>
      <template #right>
        <Button
          label="Nouveau"
          icon="oi oi-plus"
          size="small"
          :loading="creating"
          :disabled="!store"
          @click="onCreate"
        />
      </template>
    </AppToolbar>

    <main class="flex-1 min-h-0 px-6 py-4 flex flex-col gap-4">
      <Message v-if="error" severity="error" closable @close="error = ''">{{ error }}</Message>

      <!-- Nothing before the first list: it appears at once instead of growing from an empty card -->
      <template v-if="!loaded"></template>

      <!-- Same empty state as the labels page: centered, then raised by 64px (pb-32) -->
      <div
        v-else-if="inventories.length === 0"
        class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400"
      >
        <i class="oi oi-box text-4xl"></i>
        <span class="font-medium text-slate-600">Aucun inventaire</span>
      </div>

      <!-- Card like the label batches, narrower than the page (only a few columns to compare).
           Its height follows the rows, and the table scrolls inside once it reaches the bottom -->
      <div
        v-else
        class="min-h-0 w-full max-w-4xl mx-auto flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
      >
        <DataTable
          :value="inventories"
          dataKey="id"
          size="small"
          :loading="loading"
          scrollable
          scrollHeight="flex"
          :dt="TABLE_TOKENS"
          class="flex-1 min-h-0"
        >
          <Column field="created_at" header="Date">
            <template #body="slotProps">
              {{ formatDateTime(slotProps.data.created_at) }}
            </template>
          </Column>
          <Column field="articles_count" header="Articles" :pt="AMOUNT_COLUMN"></Column>
          <Column field="amounts.amount" header="Stock HT" :pt="AMOUNT_COLUMN">
            <template #body="slotProps">
              {{ formatCurrency(slotProps.data.amounts.amount) }}
            </template>
          </Column>
          <Column field="amounts.deposit_amount" header="Consignes" :pt="AMOUNT_COLUMN">
            <template #body="slotProps">
              {{ formatCurrency(slotProps.data.amounts.deposit_amount) }}
            </template>
          </Column>
          <Column header="Total" :pt="TOTAL_COLUMN">
            <template #body="slotProps">
              {{
                formatCurrency(
                  slotProps.data.amounts.amount + slotProps.data.amounts.deposit_amount,
                )
              }}
            </template>
          </Column>
          <Column style="width: 10rem" :pt="{ bodyCell: 'text-right!' }">
            <template #body="slotProps">
              <Button
                label="Imprimer"
                icon="oi oi-print"
                outlined
                size="small"
                @click="printInventory(slotProps.data)"
              />
            </template>
          </Column>
        </DataTable>
      </div>
    </main>

    <!-- Blocks every interaction while the inventory is being generated -->
    <div
      v-if="creating"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30"
    >
      <div class="flex flex-col items-center gap-4 rounded-xl bg-white px-10 py-8 shadow-sm">
        <ProgressSpinner strokeWidth="4" style="width: 3rem; height: 3rem" :dt="SPINNER_TOKENS" />
        <span class="font-medium text-slate-700">Génération de l'inventaire…</span>
      </div>
    </div>
  </div>
</template>
