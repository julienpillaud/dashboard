<script setup lang="ts">
import Badge from 'openvue/badge'
import Button from 'openvue/button'
import Column from 'openvue/column'
import DataTable from 'openvue/datatable'
import IconField from 'openvue/iconfield'
import InputIcon from 'openvue/inputicon'
import InputText from 'openvue/inputtext'
import Select from 'openvue/select'
import SelectButton from 'openvue/selectbutton'
import { useConfirm } from 'openvue/useconfirm'
import { useToast } from 'openvue/usetoast'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import AppNav from '@/components/AppNav.vue'
import AppToolbar from '@/components/AppToolbar.vue'
import ArticleColorTasteTag from '@/components/ArticleColorTasteTag.vue'
import CategoryTag from '@/components/CategoryTag.vue'
import LabelBatches from '@/components/labels/LabelBatches.vue'
import { PAGE_SIZE_OPTIONS, useArticlesSearch } from '@/composables/useArticlesSearch'
import { useLabelBatches } from '@/composables/useLabelBatches'
import { useLabelSelection } from '@/composables/useLabelSelection'
import { useStores } from '@/composables/useStores'
import type { Article } from '@/types/articles'
import { formatCurrency, formatVolume } from '@/utils/format'
import { ICON_ONLY_ON_MOBILE } from '@/utils/mobile'
import { PAGINATOR_REPORT, paginatorTemplate } from '@/utils/tables'
// =============================================================================
// State
const {
  articles,
  total,
  loading,
  loaded,
  search,
  pageSize,
  first,
  onSearch,
  clearSearch,
  onPageChange,
} = useArticlesSearch()
const { items, getQuantity, setQuantity, clear } = useLabelSelection()
const { batches, generating, excluded, excludedStoreName, fetchBatches, generate } =
  useLabelBatches()
const { stores } = useStores()
const storeId = ref<string>()
const store = computed(() => stores.value.find((value) => value.id === storeId.value))
const router = useRouter()
const toast = useToast()
const confirm = useConfirm()

type Tab = 'articles' | 'selection' | 'print'
const tab = ref<Tab>('articles')
const TABS = [
  { label: 'Articles', value: 'articles', icon: 'oi oi-list' },
  { label: 'Sélectionnés', value: 'selection', icon: 'oi oi-list-check' },
  { label: 'À imprimer', value: 'print', icon: 'oi oi-print' },
]
// =============================================================================
// Functions
// The search only filters the articles: show them as soon as the user types
const onSearchInput = () => {
  tab.value = 'articles'
  onSearch()
}

// "change" fires on an arrow click, on Enter or when leaving the field,
// so clearing the field to type another number does not remove the article
const onQuantityChange = (article: Article, event: Event) => {
  setQuantity(article, Number((event.target as HTMLInputElement).value))
}

// The selection can take a while to build: ask before losing it
const onClear = (event: MouseEvent) => {
  confirm.require({
    target: event.currentTarget as HTMLElement,
    message: 'Vider la sélection ?',
    rejectProps: { label: 'Annuler', severity: 'secondary', outlined: true, size: 'small' },
    acceptProps: { label: 'Vider', severity: 'danger', size: 'small' },
    accept: clear,
  })
}

const onGenerate = async () => {
  if (!store.value) return
  try {
    await generate(items.value, store.value)
    tab.value = 'print'
  } catch (e) {
    console.error(e)
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: 'La génération a échoué',
      life: 5000,
    })
  }
}

// One sheet per browser tab, loaded from the backend by the print page
const openPrint = (batchId: string, sheetNumber: number) => {
  const route = router.resolve({ name: 'labels-print', params: { batchId, sheetNumber } })
  window.open(route.href, '_blank')
}

// Selling price in the selected store, "—" when the article is not sold there
const getPrice = (article: Article) => {
  const price = storeId.value ? article.store_mapping[storeId.value]?.pos.price : undefined
  return price != null ? formatCurrency(price) : '—'
}
// =============================================================================
// Lifecycle
// Reloaded each time the tab is shown: other users may have generated meanwhile
watch(tab, (value) => {
  if (value === 'print') fetchBatches()
})

// Immediate: the stores are kept for the whole app and may already be loaded
watch(
  stores,
  (value) => {
    if (!storeId.value && value.length > 0) {
      storeId.value = value[0]?.id
    }
  },
  { immediate: true },
)
// =============================================================================
</script>

<template>
  <div class="h-screen flex flex-col">
    <AppNav>
      <template #center>
        <IconField>
          <InputIcon class="oi oi-search" />
          <InputText
            v-model="search"
            placeholder="Rechercher…"
            class="w-full md:w-60"
            @input="onSearchInput"
          />
          <InputIcon v-show="search" class="oi oi-times cursor-pointer" @click="clearSearch" />
        </IconField>
      </template>
    </AppNav>

    <AppToolbar>
      <template #left>
        <SelectButton
          v-model="tab"
          :options="TABS"
          optionLabel="label"
          optionValue="value"
          :allowEmpty="false"
          size="small"
        >
          <template #option="slotProps">
            <i :class="slotProps.option.icon"></i>
            <span class="hidden md:inline whitespace-nowrap">{{ slotProps.option.label }}</span>
            <Badge
              v-if="slotProps.option.value === 'selection'"
              :value="items.length"
              size="small"
            />
          </template>
        </SelectButton>
      </template>
      <template #center>
        <!-- Useless on the sheets: each one keeps the store it was generated for -->
        <Select
          v-if="tab !== 'print'"
          v-model="storeId"
          :options="stores"
          optionLabel="name"
          optionValue="id"
          placeholder="Magasin"
          :disabled="tab === 'selection' && items.length === 0"
          class="w-44 text-sm"
        />
      </template>
      <template #right>
        <Button
          v-if="tab === 'selection'"
          label="Vider"
          :pt="ICON_ONLY_ON_MOBILE"
          icon="oi oi-trash"
          severity="secondary"
          outlined
          size="small"
          :disabled="items.length === 0"
          @click="onClear"
        />
        <Button
          v-if="tab === 'selection'"
          label="Générer"
          :pt="ICON_ONLY_ON_MOBILE"
          icon="oi oi-bolt"
          size="small"
          :disabled="items.length === 0 || !store"
          :loading="generating"
          @click="onGenerate"
        />
      </template>
    </AppToolbar>

    <main class="flex-1 min-h-0 px-4 pt-2 pb-4 flex flex-col">
      <!-- ------------------------------------------------------------------ -->
      <!-- Articles -->
      <!-- Same empty state as the articles page -->
      <div
        v-if="tab === 'articles' && loaded && total === 0"
        class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400"
      >
        <i class="oi oi-barcode text-4xl"></i>
        <span class="font-medium text-slate-600">Aucun article trouvé</span>
      </div>

      <DataTable
        v-else-if="tab === 'articles'"
        :value="articles"
        dataKey="id"
        size="small"
        paginator
        paginatorPosition="top"
        :paginatorTemplate="paginatorTemplate()"
        :currentPageReportTemplate="PAGINATOR_REPORT"
        :rowsPerPageOptions="PAGE_SIZE_OPTIONS"
        lazy
        :loading="loading"
        :rows="pageSize"
        :first="first"
        :totalRecords="total"
        @page="onPageChange"
        scrollable
        scrollHeight="flex"
        class="flex-1 min-h-0"
      >
        <Column field="name" header="Nom"></Column>
        <Column field="category" header="Catégorie">
          <template #body="slotProps">
            <CategoryTag :category="slotProps.data.category" />
          </template>
        </Column>
        <Column header="Volume">
          <template #body="slotProps">
            {{ formatVolume(slotProps.data.details.volume) }}
          </template>
        </Column>
        <Column header="Couleur / Saveur">
          <template #body="slotProps">
            <ArticleColorTasteTag :details="slotProps.data.details" />
          </template>
        </Column>
        <Column header="Prix TTC">
          <template #body="slotProps">
            {{ getPrice(slotProps.data) }}
          </template>
        </Column>
        <Column header="Quantité" style="width: 7rem">
          <template #body="slotProps">
            <InputText
              type="number"
              min="0"
              :modelValue="String(getQuantity(slotProps.data.id))"
              size="small"
              class="w-16 text-center"
              @change="onQuantityChange(slotProps.data, $event)"
            />
          </template>
        </Column>
      </DataTable>

      <!-- ------------------------------------------------------------------ -->
      <!-- Selection -->
      <DataTable
        v-else-if="tab === 'selection' && items.length > 0"
        :value="items"
        dataKey="article.id"
        size="small"
        scrollable
        scrollHeight="flex"
        class="flex-1 min-h-0"
      >
        <Column field="article.name" header="Nom"></Column>
        <Column field="article.category" header="Catégorie">
          <template #body="slotProps">
            <CategoryTag :category="slotProps.data.article.category" />
          </template>
        </Column>
        <Column header="Volume">
          <template #body="slotProps">
            {{ formatVolume(slotProps.data.article.details.volume) }}
          </template>
        </Column>
        <Column header="Couleur / Saveur">
          <template #body="slotProps">
            <ArticleColorTasteTag :details="slotProps.data.article.details" />
          </template>
        </Column>
        <Column header="Prix TTC">
          <template #body="slotProps">
            {{ getPrice(slotProps.data.article) }}
          </template>
        </Column>
        <Column header="Quantité" style="width: 7rem">
          <template #body="slotProps">
            <InputText
              type="number"
              min="0"
              :modelValue="String(slotProps.data.quantity)"
              size="small"
              class="w-16 text-center"
              @change="onQuantityChange(slotProps.data.article, $event)"
            />
          </template>
        </Column>
        <Column style="width: 4rem">
          <template #body="slotProps">
            <Button
              icon="oi oi-times"
              text
              rounded
              severity="secondary"
              size="small"
              aria-label="Retirer"
              @click="setQuantity(slotProps.data.article, 0)"
            />
          </template>
        </Column>
      </DataTable>

      <!-- Empty selection: a message instead of an empty table.
           Centered, then raised by 64px (pb-32), because an exactly centered block looks too low -->
      <div
        v-else-if="tab === 'selection'"
        class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400"
      >
        <i class="oi oi-tags text-4xl"></i>
        <span class="font-medium text-slate-600">Aucun article sélectionné</span>
      </div>

      <!-- ------------------------------------------------------------------ -->
      <!-- Generated sheets -->
      <LabelBatches
        v-else
        :batches="batches"
        :excluded="excluded"
        :excludedStoreName="excludedStoreName"
        @open="openPrint"
      />
    </main>
  </div>
</template>
