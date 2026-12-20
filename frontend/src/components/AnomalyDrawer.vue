<script setup lang="ts">
import { Layers } from '@lucide/vue'
import Button from 'openvue/button'
import Drawer from 'openvue/drawer'
import { useToast } from 'openvue/usetoast'
import { computed, ref, watch } from 'vue'

import CategoryTag from '@/components/CategoryTag.vue'
import InfoCard from '@/components/InfoCard.vue'
import PosStatusTag from '@/components/PosStatusTag.vue'
import StoreCard from '@/components/StoreCard.vue'
import api from '@/services/api'
import type { Article, PosDifference, PosField, StorePosDifferences } from '@/types/articles'
import type { Store } from '@/types/stores'
import { formatCurrency, formatDateTime, formatPercent } from '@/utils/format'
import { getPosStatusDisplay } from '@/utils/posStatus'

// Side panel of the anomalies tab: the stores where the article has an issue
const props = defineProps<{
  visible: boolean
  article: Article | null
  stores: Store[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  fixed: []
}>()

const toast = useToast()
const fixing = ref(false)
// The fields that differ between the dashboard and the POS, by store id (drifted
// or out of sync stores only)
const differencesByStore = ref<Record<string, PosDifference[]>>({})

// What the button does, with its label and the messages of its result
type FixAction = 'create' | 'recreate' | 'fix'

const FIX_TEXTS: Record<FixAction, { label: string; success: string; error: string }> = {
  create: {
    label: 'Créer dans la caisse',
    success: 'Article créé dans la caisse',
    error: 'La création a échoué',
  },
  recreate: {
    label: 'Recréer dans la caisse',
    success: 'Article recréé dans la caisse',
    error: 'La recréation a échoué',
  },
  fix: {
    label: 'Corriger dans la caisse',
    success: 'Article corrigé dans la caisse',
    error: 'La correction a échoué',
  },
}

const FIELD_LABELS: Record<PosField, string> = {
  name: 'Nom',
  price: 'Prix',
  category: 'Catégorie',
  tax: 'TVA',
}

// Icon of each field, next to its two values (the category one comes from lucide,
// as in CategoryTag)
const FIELD_ICONS: Record<Exclude<PosField, 'category'>, string> = {
  name: 'oi-tag',
  price: 'oi-euro',
  tax: 'oi-percentage',
}

// The values come as text, null when empty in the POS: prices and rates are
// formatted as elsewhere
const formatValue = (field: PosField, value: string | null) => {
  if (value === null) return '—'
  if (field === 'price') return formatCurrency(Number(value))
  // Several rates if the POS has several taxes on the article
  if (field === 'tax')
    return value
      .split(', ')
      .map((rate) => formatPercent(Number(rate)))
      .join(', ')
  return value
}

const fetchDifferences = async (article: Article) => {
  try {
    const response = await api.get(`/articles/${article.id}/pos-differences`)
    const result: Record<string, PosDifference[]> = {}
    for (const store of response.data as StorePosDifferences[]) {
      result[store.store_id] = store.differences
    }
    // Another article may have been opened meanwhile
    if (props.article?.id === article.id) differencesByStore.value = result
  } catch (e) {
    console.error(e)
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: 'Le chargement des modifications faites dans la caisse a échoué',
      life: 5000,
    })
  }
}

// Only a store changed by hand in the POS, or whose last update failed, has
// differences to show
watch(
  () => props.article,
  (article) => {
    differencesByStore.value = {}
    if (!article) return
    const hasDifferences = Object.values(article.store_mapping).some(
      ({ pos }) => pos.status === 'drifted' || pos.status === 'out_of_sync',
    )
    if (hasDifferences) fetchDifferences(article)
  },
  { immediate: true },
)

// The stores with an issue, in the usual order of the stores
const issues = computed(() => {
  const article = props.article
  if (!article) return []

  const result = []
  for (const store of props.stores) {
    const posArticle = article.store_mapping[store.id]?.pos
    const display = getPosStatusDisplay(posArticle?.status)
    // No display: the store is synced
    if (posArticle && display) {
      result.push({ store, status: posArticle.status, price: posArticle.price, display })
    }
  }
  return result
})

// Only deletions in the POS: recreate. Only creations to do (failed, or mixed with
// deletions): create. Otherwise it fixes (sends the values again)
const fixAction = computed<FixAction>(() => {
  const statuses = issues.value.map((issue) => issue.status)
  if (statuses.every((status) => status === 'deleted')) return 'recreate'
  if (statuses.every((status) => status === 'not_created' || status === 'deleted')) return 'create'
  return 'fix'
})

// Makes the POS of every store match the dashboard: creates the article where its
// creation failed or where it was deleted by hand in the POS, sends its values again
// where the last update failed or where it was changed by hand in the POS (that change
// is lost)
const fixArticle = async () => {
  const article = props.article
  if (!article) return
  // Read before the call: the statuses change with it
  const texts = FIX_TEXTS[fixAction.value]

  fixing.value = true
  try {
    const fixedArticle: Article = (await api.put(`/articles/${article.id}/pos-articles`)).data
    const failedStores = props.stores.filter((store) => {
      const storeArticle = fixedArticle.store_mapping[store.id]
      return storeArticle !== undefined && storeArticle.pos.status !== 'synced'
    })
    if (failedStores.length === 0) {
      toast.add({
        severity: 'success',
        summary: texts.success,
        detail: article.name,
        life: 5000,
      })
    }
    for (const store of failedStores) {
      toast.add({
        severity: 'warn',
        summary: 'Échec Tactill',
        detail: store.name,
      })
    }
    emit('fixed')
  } catch (e) {
    console.error(e)
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: texts.error,
      life: 5000,
    })
  } finally {
    fixing.value = false
  }
}
</script>

<template>
  <!-- Not modal: the table stays usable, a click on another row shows that article.
       Not dismissable: a click outside would close it, then the row would open it again -->
  <Drawer
    :visible="visible"
    position="right"
    :modal="false"
    :dismissable="false"
    :header="article?.name"
    class="w-full! max-w-xl!"
    @update:visible="emit('update:visible', $event)"
  >
    <div v-if="article" class="flex flex-col gap-4">
      <CategoryTag :category="article.category" class="self-start" />

      <StoreCard
        v-for="issue in issues"
        :key="issue.store.id"
        :storeName="issue.store.name"
        :price="issue.price"
      >
        <template #status>
          <PosStatusTag :status="issue.status" />
        </template>

        <!-- Not in the POS: only the date the article was created in the dashboard -->
        <template v-if="issue.status === 'not_created' || issue.status === 'deleted'" #default>
          <div class="grid grid-cols-3 gap-1.5">
            <InfoCard icon="oi-calendar" label="Créé le">
              {{ formatDateTime(article.created_at) }}
            </InfoCard>
          </div>
        </template>

        <template v-else-if="differencesByStore[issue.store.id]?.length" #default>
          <div class="grid grid-cols-[1.5rem_1fr_1fr] items-center gap-1.5">
            <span />
            <span
              class="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500"
            >
              <span
                class="flex size-5.5 items-center justify-center rounded-full bg-violet-100 text-violet-600"
              >
                <i class="oi oi-desktop text-[10px]" />
              </span>
              Dashboard
            </span>
            <span
              class="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500"
            >
              <span
                class="flex size-5.5 items-center justify-center rounded-full bg-amber-100 text-amber-600"
              >
                <i class="oi oi-shop text-[10px]" />
              </span>
              Caisse
            </span>

            <template
              v-for="difference in differencesByStore[issue.store.id]"
              :key="difference.field"
            >
              <span
                class="flex size-6 items-center justify-center rounded-full bg-violet-100 text-violet-600"
                :title="FIELD_LABELS[difference.field]"
              >
                <Layers v-if="difference.field === 'category'" :size="12" />
                <i v-else :class="['oi', FIELD_ICONS[difference.field], 'text-xs']" />
              </span>
              <span
                class="flex min-h-8.5 items-center rounded-md border border-slate-100 bg-linear-to-b from-[#fafaff] to-slate-50 px-2.5 py-1.5 text-[13px] font-medium text-slate-800"
              >
                {{ formatValue(difference.field, difference.app) }}
              </span>
              <span
                class="flex min-h-8.5 items-center rounded-md border border-amber-300 bg-linear-to-b from-[#fafaff] to-slate-50 px-2.5 py-1.5 text-[13px]"
                :class="difference.pos === null ? 'text-slate-300' : 'font-medium text-slate-800'"
              >
                {{ formatValue(difference.field, difference.pos) }}
              </span>
            </template>
          </div>
        </template>
      </StoreCard>

      <!-- Right under the issues it fixes: one action for every store -->
      <Button
        :label="FIX_TEXTS[fixAction].label"
        icon="oi oi-send"
        :loading="fixing"
        class="self-start"
        @click="fixArticle"
      />
    </div>
  </Drawer>
</template>
