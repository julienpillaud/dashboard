<script setup lang="ts">
import Button from 'openvue/button'
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import LabelSheet from '@/components/labels/LabelSheet.vue'
import api from '@/services/api'
import type { LabelBatch } from '@/types/labels'
import { formatDateTime } from '@/utils/format'
import { LABEL_FORMAT_NAMES, groupSheets } from '@/utils/labels'
// =============================================================================
// State
const route = useRoute()
const batch = ref<LabelBatch>()
const loading = ref(true)

// The sheet number in the URL, with its group to show "2/3"
const current = computed(() => {
  if (!batch.value) return undefined
  const number = Number(route.params.sheetNumber)
  for (const group of groupSheets(batch.value)) {
    const item = group.sheets.find((other) => other.number === number)
    if (item) return { ...item, count: group.sheets.length }
  }
  return undefined
})
// =============================================================================
// Functions
const print = () => window.print()
// =============================================================================
// Lifecycle
onMounted(async () => {
  try {
    const response = await api.get(`/label-batches/${route.params.batchId}`)
    batch.value = response.data
    // What changes from one print tab to another comes first: "Petit 2/3 · Magasin"
    // (also the default file name when saving as PDF)
    if (current.value) {
      const format = LABEL_FORMAT_NAMES[current.value.sheet.label_format]
      document.title = `${format} ${current.value.position}/${current.value.count} · ${batch.value?.store_name}`
    }
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})
// =============================================================================
</script>

<template>
  <div class="min-h-screen bg-slate-100 print:bg-white">
    <!-- Screen only -->
    <header
      class="sticky top-0 z-10 flex items-center justify-between bg-white px-6 h-16 shadow-sm print:hidden"
    >
      <span v-if="batch && current" class="font-medium text-slate-700">
        {{ batch.store_name }} · {{ LABEL_FORMAT_NAMES[current.sheet.label_format] }} ·
        {{ current.position }}/{{ current.count }} · {{ formatDateTime(batch.created_at) }}
      </span>
      <span v-else></span>
      <Button label="Imprimer" icon="oi oi-print" :disabled="!current" @click="print" />
    </header>

    <main class="flex flex-col items-center p-6 print:block print:p-0">
      <LabelSheet
        v-if="current"
        :sheet="current.sheet"
        class="shrink-0 shadow-md print:shadow-none"
      />
      <span v-else-if="!loading" class="py-16 text-slate-500">Planche introuvable</span>
    </main>
  </div>
</template>

<style>
/* The printer page is the sheet itself: A4 landscape, no browser margins (no URL, no date) */
@page {
  size: A4 landscape;
  margin: 0;
}
</style>
