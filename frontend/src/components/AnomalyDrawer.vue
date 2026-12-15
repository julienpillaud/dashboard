<script setup lang="ts">
import Button from 'openvue/button'
import Drawer from 'openvue/drawer'
import { useToast } from 'openvue/usetoast'
import { computed, ref, watch } from 'vue'

import CategoryTag from '@/components/CategoryTag.vue'
import PosStatusTag from '@/components/PosStatusTag.vue'
import api from '@/services/api'
import type { Article, PosDifference, PosField, StorePosDifferences } from '@/types/articles'
import type { Store } from '@/types/stores'
import { formatCurrency, formatPercent } from '@/utils/format'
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
// The fields changed by hand in the POS, by store id (drifted stores only)
const differencesByStore = ref<Record<string, PosDifference[]>>({})

const FIELD_LABELS: Record<PosField, string> = {
  name: 'Nom',
  price: 'Prix',
  category: 'Catégorie',
  tax: 'TVA',
}

// The values come as text: prices and rates are formatted as elsewhere
const formatValue = (field: PosField, value: string | null) => {
  if (value === null) return field === 'price' ? 'Aucun prix' : 'Inconnue'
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

// Only a drifted store has differences to show
watch(
  () => props.article,
  (article) => {
    differencesByStore.value = {}
    if (!article) return
    const drifted = Object.values(article.store_mapping).some((pos) => pos.status === 'drifted')
    if (drifted) fetchDifferences(article)
  },
  { immediate: true },
)

// The stores with an issue, in the usual order of the stores
const issues = computed(() => {
  const article = props.article
  if (!article) return []

  const result = []
  for (const store of props.stores) {
    const status = article.store_mapping[store.id]?.status
    const display = getPosStatusDisplay(status)
    // No display: the store is synced
    if (display) result.push({ store, status, display })
  }
  return result
})

// Only creations to do: the button says so, otherwise it fixes (sends the values again)
const onlyCreations = computed(() => issues.value.every((issue) => issue.status === 'not_created'))

// Makes the POS of every store match the dashboard: creates the article where its
// creation failed, sends its values again where the last update failed or where it
// was changed by hand in the POS (that change is lost)
const fixArticle = async () => {
  const article = props.article
  if (!article) return
  // Read before the call: the statuses change with it
  const creating = onlyCreations.value

  fixing.value = true
  try {
    const fixedArticle: Article = (await api.put(`/articles/${article.id}/pos-articles`)).data
    const failedStores = Object.values(fixedArticle.store_mapping).filter(
      (pos) => pos.status !== 'synced',
    )
    if (failedStores.length === 0) {
      toast.add({
        severity: 'success',
        summary: creating ? 'Article créé dans la caisse' : 'Article corrigé dans la caisse',
        detail: article.name,
        life: 5000,
      })
    }
    for (const pos of failedStores) {
      toast.add({
        severity: 'warn',
        summary: 'Échec Tactill',
        detail: pos.store_name,
      })
    }
    emit('fixed')
  } catch (e) {
    console.error(e)
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: creating ? 'La création a échoué' : 'La correction a échoué',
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
    class="w-xl!"
    @update:visible="emit('update:visible', $event)"
  >
    <div v-if="article" class="flex flex-col gap-4">
      <CategoryTag :category="article.category" class="self-start" />

      <section
        v-for="issue in issues"
        :key="issue.store.id"
        class="flex flex-col gap-2 border border-slate-200 rounded-md p-3"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="font-bold">{{ issue.store.name }}</span>
          <PosStatusTag :status="issue.status" />
        </div>
        <div
          v-if="differencesByStore[issue.store.id]"
          class="mt-2 grid grid-cols-[auto_auto_auto] items-center gap-x-6 gap-y-1 self-center text-sm"
        >
          <span />
          <span class="text-xs text-slate-400">Dashboard</span>
          <span class="text-xs text-slate-400">Caisse</span>
          <template
            v-for="difference in differencesByStore[issue.store.id]"
            :key="difference.field"
          >
            <span class="text-xs text-slate-500">{{ FIELD_LABELS[difference.field] }}</span>
            <span>{{ formatValue(difference.field, difference.app) }}</span>
            <span
              class="font-medium"
              :class="difference.pos === null ? 'italic text-slate-400' : 'text-amber-600'"
            >
              {{ formatValue(difference.field, difference.pos) }}
            </span>
          </template>
        </div>
      </section>

      <!-- Right under the issues it fixes: one action for every store -->
      <Button
        :label="onlyCreations ? 'Créer dans la caisse' : 'Corriger dans la caisse'"
        icon="oi oi-send"
        :loading="fixing"
        class="self-start"
        @click="fixArticle"
      />
    </div>
  </Drawer>
</template>
