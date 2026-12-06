<script setup lang="ts">
import Button from 'openvue/button'
import Column from 'openvue/column'
import DataTable, { type DataTableRowClickEvent } from 'openvue/datatable'
import IconField from 'openvue/iconfield'
import InputIcon from 'openvue/inputicon'
import InputText from 'openvue/inputtext'
import Tag from 'openvue/tag'
import { ref } from 'vue'

import AppNav from '@/components/AppNav.vue'
import AppToolbar from '@/components/AppToolbar.vue'
import ArticleFormDialog from '@/components/ArticleFormDialog.vue'
import { useArticleDetailOptions } from '@/composables/useArticleDetailOptions'
import { PAGE_SIZE_OPTIONS, useArticlesSearch } from '@/composables/useArticlesSearch'
import type { Article } from '@/types/articles'
import { getColorStyle } from '@/utils/colors'
import { formatNumber, formatPercent, formatCurrency, formatVolume } from '@/utils/format'
import {
  getMarginAmount,
  getMarginRate,
  getMarginAmountSeverity,
  getMarginRateSeverity,
} from '@/utils/margins'
import { NUMBER_COLUMN } from '@/utils/tables'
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
  fetchArticles,
  onSearch,
  clearSearch,
  onPageChange,
} = useArticlesSearch()
const { getColorCode } = useArticleDetailOptions()
const expandedRows = ref({})
const dialogVisible = ref(false)

const selectedArticle = ref<Article | null>(null)
// =============================================================================
// Functions
const onArticleSaved = () => {
  dialogVisible.value = false
  fetchArticles()
}

const mappingToRows = (parent: Article) =>
  Object.entries(parent.store_mapping ?? {}).map(([key, article]) => {
    const input = {
      price: article.price,
      totalCost: parent.total_cost != null ? parent.total_cost : null,
      taxRate: parent.tax_rate != null ? parent.tax_rate : null,
    }
    return {
      key,
      ...article,
      marginAmount: getMarginAmount(input),
      marginRate: getMarginRate(input),
    }
  })

const onRowClick = (event: DataTableRowClickEvent) => {
  selectedArticle.value = event.data
  dialogVisible.value = true
}

const openCreateDialog = () => {
  selectedArticle.value = null
  dialogVisible.value = true
}
// =============================================================================
</script>

<template>
  <div class="h-screen flex flex-col">
    <AppNav>
      <template #center>
        <IconField>
          <InputIcon class="oi oi-search" />
          <InputText v-model="search" placeholder="Rechercher…" class="w-60" @input="onSearch" />
          <InputIcon v-show="search" class="oi oi-times cursor-pointer" @click="clearSearch" />
        </IconField>
      </template>
    </AppNav>

    <AppToolbar>
      <template #right>
        <Button label="Nouveau" icon="oi oi-plus" size="small" @click="openCreateDialog" />
      </template>
    </AppToolbar>

    <main class="flex-1 min-h-0 px-6 py-4 flex flex-col">
      <!-- Same empty state as the other pages: centered, then raised by 64px (pb-32) -->
      <div
        v-if="loaded && total === 0"
        class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400"
      >
        <i class="oi oi-barcode text-4xl"></i>
        <span class="font-medium text-slate-600">Aucun article trouvé</span>
      </div>

      <DataTable
        v-else
        v-model:expandedRows="expandedRows"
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
        @row-click="onRowClick"
        rowHover
        :rowClass="() => 'cursor-pointer'"
        scrollable
        scrollHeight="flex"
        class="flex-1 min-h-0"
      >
        <Column expander style="width: 3rem" />
        <Column field="name" header="Nom"></Column>
        <Column field="category" header="Catégorie"></Column>
        <!-- Alcool -->
        <Column field="details.alcohol_by_volume" header="Alcool" :pt="NUMBER_COLUMN">
          <template #body="slotProps">
            {{
              slotProps.data.details.alcohol_by_volume
                ? formatNumber(slotProps.data.details.alcohol_by_volume)
                : ''
            }}
          </template>
        </Column>
        <!-- Volume -->
        <Column header="Volume">
          <template #body="slotProps">
            {{ formatVolume(slotProps.data.details.volume) }}
          </template>
        </Column>
        <!-- Région -->
        <Column field="details.origin.name" header="Région">
          <template #body="slotProps">
            <Tag
              v-if="slotProps.data.details.origin"
              style="border: 1px solid #d1d5db; background: transparent; color: #4b5563"
            >
              <div class="flex items-center gap-2">
                <img
                  v-if="slotProps.data.details.origin?.code"
                  :src="`https://flagcdn.com/${slotProps.data.details.origin.code.toLowerCase()}.svg`"
                  width="18"
                />
                <span class="text-base">{{ slotProps.data.details.origin?.name }}</span>
              </div>
            </Tag>
          </template>
        </Column>
        <!-- Couleur -->
        <Column field="details.color" header="Couleur">
          <template #body="slotProps">
            <Tag
              v-if="slotProps.data.details.color"
              :value="slotProps.data.details.color"
              :style="getColorStyle(getColorCode(slotProps.data.details.color))"
            />
          </template>
        </Column>
        <!-- Saveur -->
        <Column field="details.taste" header="Saveur"></Column>
        <!-- Fournisseur -->
        <Column field="distributor" header="Fournisseur"></Column>
        <!-- Prix HT -->
        <Column field="total_cost" header="Prix HT" :pt="NUMBER_COLUMN">
          <template #body="slotProps">
            {{ formatCurrency(slotProps.data.total_cost, 4) }}
          </template>
        </Column>
        <!-- TVA -->
        <Column field="tax_rate" header="TVA" :pt="NUMBER_COLUMN">
          <template #body="slotProps">
            {{ formatPercent(slotProps.data.tax_rate) }}
          </template>
        </Column>
        <!-- ------------------------------------------------------------------ -->
        <!-- Expansion -->
        <template #expansion="slotProps">
          <div class="p-2">
            <DataTable
              :value="mappingToRows(slotProps.data)"
              size="small"
              class="max-w-4xl mx-auto"
            >
              <Column field="store_name" header="Magasin" bodyClass="font-bold"></Column>
              <Column field="price" header="Prix">
                <template #body="slotProps">
                  <Tag :value="formatCurrency(slotProps.data.price)" rounded></Tag>
                </template>
              </Column>
              <Column field="marginAmount" header="Marge (€)">
                <template #body="slotProps">
                  <Tag
                    :value="formatCurrency(slotProps.data.marginAmount)"
                    :severity="getMarginAmountSeverity(slotProps.data.marginAmount)"
                  />
                </template>
              </Column>
              <Column field="marginRate" header="Marge (%)">
                <template #body="slotProps">
                  <Tag
                    :value="formatPercent(slotProps.data.marginRate)"
                    :severity="getMarginRateSeverity(slotProps.data.marginRate)"
                  />
                </template>
              </Column>
              <Column header="Stock">
                <template #body="slotProps">
                  <Tag
                    :value="slotProps.data.raw.stock_quantity"
                    :severity="slotProps.data.raw.stock_quantity > 0 ? 'success' : 'danger'"
                    rounded
                  />
                </template>
              </Column>
            </DataTable>
          </div>
        </template>
        <!-- ------------------------------------------------------------------ -->
      </DataTable>
    </main>

    <ArticleFormDialog
      v-model:visible="dialogVisible"
      :article="selectedArticle"
      @saved="onArticleSaved"
    />
  </div>
</template>
