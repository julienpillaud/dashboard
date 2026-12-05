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
import Tag from 'openvue/tag'
import { ref, watch } from 'vue'

import AppNav from '@/components/AppNav.vue'
import { PAGE_SIZE_OPTIONS, useArticlesSearch } from '@/composables/useArticlesSearch'
import { useLabelBatch } from '@/composables/useLabelBatch'
import { useStores } from '@/composables/useStores'
import type { Article } from '@/types/articles'
import { getColorStyle } from '@/utils/colors'
import { formatCurrency, formatVolume } from '@/utils/format'
// =============================================================================
// State
const { articles, total, loading, search, pageSize, first, onSearch, clearSearch, onPageChange } =
  useArticlesSearch()
const { items, getQuantity, setQuantity } = useLabelBatch()
const { stores } = useStores()
const storeId = ref<string>()

type Tab = 'articles' | 'batch'
const tab = ref<Tab>('articles')
const TABS = [
  { label: 'Articles', value: 'articles' },
  { label: 'Sélectionnés', value: 'batch' },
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

// Selling price in the selected store, "—" when the article is not sold there
const getPrice = (article: Article) => {
  const price = storeId.value ? article.store_mapping[storeId.value]?.price : undefined
  return price != null ? formatCurrency(price) : '—'
}
// =============================================================================
// Lifecycle
watch(stores, (value) => {
  if (!storeId.value && value.length > 0) {
    storeId.value = value[0]?.id
  }
})
// =============================================================================
</script>

<template>
  <div class="h-screen flex flex-col">
    <AppNav>
      <template #center>
        <IconField>
          <InputIcon class="oi oi-search" />
          <InputText v-model="search" placeholder="Rechercher…" @input="onSearchInput" />
          <InputIcon v-show="search" class="oi oi-times cursor-pointer" @click="clearSearch" />
        </IconField>
      </template>
      <template #actions>
        <SelectButton
          v-model="tab"
          :options="TABS"
          optionLabel="label"
          optionValue="value"
          :allowEmpty="false"
          class="mr-4"
        >
          <template #option="slotProps">
            {{ slotProps.option.label }}
            <!-- Hidden but still taking its place when empty, so the selector never changes width -->
            <Badge
              v-if="slotProps.option.value === 'batch'"
              :value="items.length"
              size="small"
              :class="{ invisible: items.length === 0 }"
            />
          </template>
        </SelectButton>
        <Select
          v-model="storeId"
          :options="stores"
          optionLabel="name"
          optionValue="id"
          placeholder="Magasin"
          class="w-64"
        />
      </template>
    </AppNav>

    <main class="flex-1 min-h-0 px-6 py-6 flex flex-col">
      <!-- ------------------------------------------------------------------ -->
      <!-- Articles -->
      <DataTable
        v-if="tab === 'articles'"
        :value="articles"
        dataKey="id"
        size="small"
        paginator
        paginatorPosition="top"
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
        <Column field="category" header="Catégorie"></Column>
        <Column header="Volume">
          <template #body="slotProps">
            {{ formatVolume(slotProps.data.details.volume) }}
          </template>
        </Column>
        <Column header="Couleur / Saveur">
          <template #body="slotProps">
            <Tag
              v-if="slotProps.data.details.color"
              :value="slotProps.data.details.color"
              :style="getColorStyle(slotProps.data.details.color)"
            />
            <span v-else>{{ slotProps.data.details.taste }}</span>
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
      <!-- Batch -->
      <DataTable
        v-else-if="items.length > 0"
        :value="items"
        dataKey="article.id"
        size="small"
        scrollable
        scrollHeight="flex"
        class="flex-1 min-h-0"
      >
        <Column field="article.name" header="Nom"></Column>
        <Column field="article.category" header="Catégorie"></Column>
        <Column header="Volume">
          <template #body="slotProps">
            {{ formatVolume(slotProps.data.article.details.volume) }}
          </template>
        </Column>
        <Column header="Couleur / Saveur">
          <template #body="slotProps">
            <Tag
              v-if="slotProps.data.article.details.color"
              :value="slotProps.data.article.details.color"
              :style="getColorStyle(slotProps.data.article.details.color)"
            />
            <span v-else>{{ slotProps.data.article.details.taste }}</span>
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

      <!-- Empty batch: a message instead of an empty table -->
      <div v-else class="flex-1 flex flex-col items-center justify-center gap-3 text-slate-400">
        <i class="oi oi-tags text-4xl"></i>
        <span class="font-medium text-slate-600">Aucun article sélectionné</span>
        <span class="text-sm">
          Saisissez une quantité dans l'onglet Articles pour ajouter des étiquettes
        </span>
      </div>
    </main>
  </div>
</template>
