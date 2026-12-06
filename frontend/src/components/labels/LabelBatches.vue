<script setup lang="ts">
import Button from 'openvue/button'
import Message from 'openvue/message'

import type { ExcludedArticle } from '@/composables/useLabelBatches'
import type { LabelBatch, LabelExclusionReason } from '@/types/labels'
import { formatDateTime } from '@/utils/format'
import { LABEL_FORMAT_NAMES, groupSheets } from '@/utils/labels'

defineProps<{
  batches: LabelBatch[]
  excluded: ExcludedArticle[]
  excludedStoreName: string
}>()
defineEmits<{ open: [batchId: string, sheetNumber: number] }>()

const REASONS: Record<LabelExclusionReason, string> = {
  article_not_found: 'article introuvable',
  category_not_found: 'catégorie introuvable',
}
</script>

<template>
  <!-- Same layout as the empty selection: centered, then raised by 64px (pb-32),
       because an exactly centered block looks too low -->
  <div
    v-if="batches.length === 0"
    class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400"
  >
    <i class="oi oi-print text-4xl"></i>
    <span class="font-medium text-slate-600">Aucune planche générée</span>
  </div>

  <!-- Small padding so the card shadows are not cut by the scroll area -->
  <div v-else class="flex-1 min-h-0 overflow-auto p-1">
    <div class="max-w-2xl mx-auto flex flex-col gap-4">
      <Message v-if="excluded.length > 0" severity="warn">
        Dernière génération à {{ excludedStoreName }}, non générés :
        {{ excluded.map((article) => `${article.name} (${REASONS[article.reason]})`).join(', ') }}
      </Message>

      <!-- One card per click on "Générer" -->
      <div
        v-for="batch in batches"
        :key="batch.id"
        class="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
      >
        <!-- Two tones: light violet header, white body -->
        <div class="flex items-center gap-3 px-5 py-3 bg-violet-50 border-b border-violet-100">
          <span
            class="flex size-9 items-center justify-center rounded-full bg-white text-violet-600"
          >
            <i class="oi oi-tags"></i>
          </span>
          <div class="flex flex-col">
            <span class="font-semibold text-slate-800">{{ batch.store_name }}</span>
            <span class="text-xs text-slate-500">{{ formatDateTime(batch.created_at) }}</span>
          </div>
        </div>

        <div class="px-5 py-4 flex flex-col gap-3">
          <div
            v-for="group in groupSheets(batch)"
            :key="group.format"
            class="grid grid-cols-[8rem_1fr] items-center"
          >
            <span class="text-xs font-medium uppercase tracking-wide text-slate-500">
              {{ LABEL_FORMAT_NAMES[group.format] }} format
            </span>
            <div class="flex flex-wrap gap-2">
              <Button
                v-for="item in group.sheets"
                :key="item.number"
                :label="`${item.position}/${group.sheets.length}`"
                icon="oi oi-external-link"
                outlined
                size="small"
                @click="$emit('open', batch.id, item.number)"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
