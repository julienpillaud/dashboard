<script setup lang="ts">
import Badge from 'openvue/badge'
import Button from 'openvue/button'
import Column from 'openvue/column'
import DataTable, { type DataTableRowClickEvent } from 'openvue/datatable'
import IconField from 'openvue/iconfield'
import InputIcon from 'openvue/inputicon'
import InputText from 'openvue/inputtext'
import SelectButton from 'openvue/selectbutton'
import Tag from 'openvue/tag'
import { useToast } from 'openvue/usetoast'
import { computed, onMounted, ref, watch } from 'vue'

import AnomalyDrawer from '@/components/AnomalyDrawer.vue'
import AppNav from '@/components/AppNav.vue'
import AppOverlay from '@/components/AppOverlay.vue'
import AppToolbar from '@/components/AppToolbar.vue'
import ArticleColorTasteTag from '@/components/ArticleColorTasteTag.vue'
import ArticleFormDialog from '@/components/ArticleFormDialog.vue'
import CategoryTag from '@/components/CategoryTag.vue'
import OrphanDrawer from '@/components/OrphanDrawer.vue'
import PosStatusTag from '@/components/PosStatusTag.vue'
import { useAnomalies } from '@/composables/useAnomalies'
import { PAGE_SIZE_OPTIONS, useArticlesSearch } from '@/composables/useArticlesSearch'
import { useOrphans } from '@/composables/useOrphans'
import { useStores } from '@/composables/useStores'
import api from '@/services/api'
import type { Article, PosStatus } from '@/types/articles'
import type { OrphanArticle } from '@/types/orphans'
import { formatNumber, formatPercent, formatCurrency, formatVolume } from '@/utils/format'
import {
  getMarginAmount,
  getMarginRate,
  getMarginAmountSeverity,
  getMarginRateSeverity,
} from '@/utils/margins'
import { ICON_ONLY_ON_MOBILE } from '@/utils/mobile'
import {
  CARD_TABLE_TOKENS,
  NUMBER_COLUMN,
  PAGINATOR_REPORT,
  paginatorTemplate,
} from '@/utils/tables'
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
const {
  anomalies,
  total: anomaliesTotal,
  loading: anomaliesLoading,
  loaded: anomaliesLoaded,
  fetchAnomalies,
} = useAnomalies()
const { orphans, loading: orphansLoading, loaded: orphansLoaded, fetchOrphans } = useOrphans()
const { stores } = useStores()
const toast = useToast()
const expandedRows = ref({})
const synchronizing = ref(false)
const dialogVisible = ref(false)
// Changed on each opening: the dialog is recreated with a fresh form
const dialogKey = ref(0)

const selectedArticle = ref<Article | null>(null)
const anomalyDrawerVisible = ref(false)
const selectedAnomaly = ref<Article | null>(null)
const orphanDrawerVisible = ref(false)
const selectedOrphan = ref<OrphanArticle | null>(null)

type Tab = 'articles' | 'anomalies'
const tab = ref<Tab>('articles')
const TABS = [
  { label: 'Articles', value: 'articles', icon: 'oi oi-list' },
  { label: 'Anomalies', value: 'anomalies', icon: 'oi oi-exclamation-triangle' },
]
// =============================================================================
// Computed
// Counter on the tab: the articles with an issue, and the articles created in a POS
const anomaliesCount = computed(() => anomaliesTotal.value + orphans.value.length)

// One table: the articles with an issue, then the articles created in a POS
type AnomalyRow = Article | OrphanArticle
const anomalyRows = computed<AnomalyRow[]>(() => [...anomalies.value, ...orphans.value])
const isOrphan = (row: AnomalyRow): row is OrphanArticle => 'pos_id' in row
// =============================================================================
// Functions
// The search only filters the articles: show them as soon as the user types
const onSearchInput = () => {
  tab.value = 'articles'
  onSearch()
}

const onArticleSaved = () => {
  dialogVisible.value = false
  fetchArticles()
  // Saving an article may fix (or cause) an anomaly: refresh the table and the counter
  fetchAnomalies()
}

// The article may still have an issue (the POS failed again): the panel follows the reload
const onAnomalyFixed = () => {
  fetchArticles()
  fetchAnomalies()
}

// Deleted from the POS: no longer an anomaly
const onOrphanDeleted = () => {
  orphanDrawerVisible.value = false
  fetchOrphans()
}

// Reads every POS: refreshes the stocks and detects the changes made by hand in a POS
const synchronize = async () => {
  synchronizing.value = true
  try {
    const result = (await api.post('/articles/synchronize')).data
    toast.add({
      severity: 'success',
      summary: 'Synchronisation terminée',
      detail: `${result.updated} article(s) mis à jour`,
      life: 5000,
    })
    // The API gives the slugs of the stores whose POS did not answer
    for (const slug of result.failed_stores) {
      const store = stores.value.find((value) => value.slug === slug)
      toast.add({
        severity: 'warn',
        summary: 'Caisse injoignable',
        detail: store?.name ?? slug,
      })
    }
    fetchArticles()
    fetchAnomalies()
    fetchOrphans()
  } catch (e) {
    console.error(e)
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: 'La synchronisation a échoué',
      life: 5000,
    })
  } finally {
    synchronizing.value = false
  }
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

// The issues of an article, in the order of the stores: each one once, even in several stores
const getAnomalyStatuses = (article: Article) => {
  const result: PosStatus[] = []
  for (const store of stores.value) {
    const status = article.store_mapping[store.id]?.status
    if (status && status !== 'synced' && !result.includes(status)) result.push(status)
  }
  return result
}

const onRowClick = (event: DataTableRowClickEvent) => {
  selectedArticle.value = event.data
  dialogKey.value++
  dialogVisible.value = true
}

// One panel at a time: both open on the right
const onAnomalyClick = (event: DataTableRowClickEvent) => {
  if (isOrphan(event.data)) {
    anomalyDrawerVisible.value = false
    selectedOrphan.value = event.data
    orphanDrawerVisible.value = true
    return
  }
  orphanDrawerVisible.value = false
  selectedAnomaly.value = event.data
  anomalyDrawerVisible.value = true
}

const openCreateDialog = () => {
  selectedArticle.value = null
  dialogKey.value++
  dialogVisible.value = true
}
// =============================================================================
// Lifecycle
// Loaded with the page for the counter on the tab
onMounted(() => {
  fetchAnomalies()
  fetchOrphans()
})

// Reloaded each time the tab is shown: the statuses change with each save
watch(tab, (value) => {
  if (value === 'anomalies') {
    fetchAnomalies()
    fetchOrphans()
  } else {
    anomalyDrawerVisible.value = false
    orphanDrawerVisible.value = false
  }
})

// After a reload, the panel shows the fresh article, or closes when it has no more issue
watch(anomalies, (value) => {
  if (!selectedAnomaly.value) return
  const id = selectedAnomaly.value.id
  selectedAnomaly.value = value.find((article) => article.id === id) ?? null
  if (!selectedAnomaly.value) anomalyDrawerVisible.value = false
})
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
            <!-- Only when there is something to look at -->
            <Badge
              v-if="slotProps.option.value === 'anomalies' && anomaliesCount > 0"
              :value="anomaliesCount"
              severity="warn"
              size="small"
            />
          </template>
        </SelectButton>
      </template>
      <!-- Both tabs: the synchronization updates the articles (stocks) and the anomalies -->
      <template #right>
        <div class="flex items-center gap-2">
          <Button
            label="Synchroniser"
            :pt="ICON_ONLY_ON_MOBILE"
            icon="oi oi-sync"
            severity="secondary"
            size="small"
            :loading="synchronizing"
            @click="synchronize"
          />
          <Button
            label="Nouveau"
            :pt="ICON_ONLY_ON_MOBILE"
            icon="oi oi-plus"
            size="small"
            @click="openCreateDialog"
          />
        </div>
      </template>
    </AppToolbar>

    <main class="flex-1 min-h-0 px-4 pt-2 pb-4 flex flex-col">
      <!-- Same empty state as the other pages: centered, then raised by 64px (pb-32) -->
      <!-- ------------------------------------------------------------------ -->
      <!-- Articles -->
      <div
        v-if="tab === 'articles' && loaded && total === 0"
        class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400"
      >
        <i class="oi oi-barcode text-4xl"></i>
        <span class="font-medium text-slate-600">Aucun article trouvé</span>
      </div>

      <DataTable
        v-else-if="tab === 'articles'"
        v-model:expandedRows="expandedRows"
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
        @row-click="onRowClick"
        rowHover
        :rowClass="() => 'cursor-pointer'"
        scrollable
        scrollHeight="flex"
        class="flex-1 min-h-0"
      >
        <Column expander style="width: 3rem" />
        <Column field="name" header="Nom"></Column>
        <Column field="category" header="Catégorie">
          <template #body="slotProps">
            <CategoryTag :category="slotProps.data.category" />
          </template>
        </Column>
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
                  class="max-w-none"
                />
                <span>{{ slotProps.data.details.origin?.name }}</span>
              </div>
            </Tag>
          </template>
        </Column>
        <!-- Couleur / Saveur -->
        <Column header="Couleur / Saveur">
          <template #body="slotProps">
            <ArticleColorTasteTag :details="slotProps.data.details" />
          </template>
        </Column>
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

      <!-- ------------------------------------------------------------------ -->
      <!-- Anomalies: the articles, the issues of each store are in the side panel,
           then the articles created by hand in a POS, in their own side panel.
           Card like the inventories, narrower than the page (only a few columns) -->
      <div
        v-else-if="!anomaliesLoaded || !orphansLoaded || anomalyRows.length > 0"
        class="min-h-0 w-full max-w-6xl mx-auto flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
      >
        <DataTable
          :value="anomalyRows"
          dataKey="id"
          size="small"
          :loading="anomaliesLoading || orphansLoading"
          @row-click="onAnomalyClick"
          rowHover
          :rowClass="() => 'cursor-pointer'"
          scrollable
          scrollHeight="flex"
          :dt="CARD_TABLE_TOKENS"
          class="flex-1 min-h-0"
        >
          <Column field="name" header="Nom"></Column>
          <Column field="category" header="Catégorie">
            <template #body="slotProps">
              <CategoryTag :category="slotProps.data.category" />
            </template>
          </Column>
          <Column header="Anomalies">
            <template #body="slotProps">
              <!-- Same look as the other changes made by hand in the POS -->
              <Tag v-if="isOrphan(slotProps.data)" severity="danger">
                <i class="oi oi-user-plus text-xs" />
                <span>Créé dans la caisse</span>
              </Tag>
              <div v-else class="flex flex-wrap gap-1">
                <PosStatusTag
                  v-for="status in getAnomalyStatuses(slotProps.data)"
                  :key="status"
                  :status="status"
                />
              </div>
            </template>
          </Column>
          <!-- Shows that a click on the row opens the details -->
          <Column style="width: 3rem" :pt="{ bodyCell: 'text-right!' }">
            <template #body>
              <i class="oi oi-chevron-right text-slate-400"></i>
            </template>
          </Column>
        </DataTable>
      </div>

      <div
        v-else
        class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400"
      >
        <i class="oi oi-check-circle text-4xl"></i>
        <span class="font-medium text-slate-600">Aucune anomalie</span>
      </div>
    </main>

    <AnomalyDrawer
      v-model:visible="anomalyDrawerVisible"
      :article="selectedAnomaly"
      :stores="stores"
      @fixed="onAnomalyFixed"
    />

    <OrphanDrawer
      v-model:visible="orphanDrawerVisible"
      :orphan="selectedOrphan"
      @deleted="onOrphanDeleted"
    />

    <ArticleFormDialog
      :key="dialogKey"
      v-model:visible="dialogVisible"
      :article="selectedArticle"
      @saved="onArticleSaved"
    />

    <!-- Blocks every interaction: a change made meanwhile could be overwritten -->
    <AppOverlay v-if="synchronizing" message="Synchronisation avec les caisses…" />
  </div>
</template>
