<script setup lang="ts">
import Button from 'openvue/button'
import Drawer from 'openvue/drawer'
import { useToast } from 'openvue/usetoast'
import { computed, ref } from 'vue'

import CategoryTag from '@/components/CategoryTag.vue'
import PosStatusTag from '@/components/PosStatusTag.vue'
import api from '@/services/api'
import type { Article } from '@/types/articles'
import type { Store } from '@/types/stores'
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

// Makes the POS of every store match the app: creates the article where it is
// missing, sends it again where the last update failed
const fixArticle = async () => {
  const article = props.article
  if (!article) return

  fixing.value = true
  try {
    const fixedArticle: Article = (await api.put(`/articles/${article.id}/pos-articles`)).data
    const failedStores = Object.values(fixedArticle.store_mapping).filter(
      (pos) => pos.status !== 'synced',
    )
    if (failedStores.length === 0) {
      toast.add({
        severity: 'success',
        summary: 'Article corrigé',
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
      detail: 'La correction a échoué',
      life: 5000,
    })
  } finally {
    fixing.value = false
  }
}
</script>

<template>
  <!-- Not modal: the table stays usable, a click on another row shows that article -->
  <Drawer
    :visible="visible"
    position="right"
    :modal="false"
    :header="article?.name"
    class="w-md!"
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
        <p class="text-sm text-slate-600">{{ issue.display.description }}</p>
      </section>

      <!-- Right under the issues it fixes: one action for every store -->
      <Button
        label="Corriger"
        icon="oi oi-wrench"
        :loading="fixing"
        class="self-start"
        @click="fixArticle"
      />
    </div>
  </Drawer>
</template>
