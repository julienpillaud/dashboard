<script setup lang="ts">
import { formatCurrency } from '@/utils/format'

// A store in the side panels: its name and price, then its details if any
defineProps<{
  storeName: string
  price: number | null
}>()
</script>

<template>
  <section class="overflow-hidden rounded-lg border border-slate-200 shadow-sm">
    <div
      class="flex items-center justify-between gap-2 px-3.5 py-3"
      :class="{ 'border-b border-slate-100': $slots.default }"
    >
      <!-- Nothing breaks in the middle: the status goes whole under the name when it lacks room -->
      <div class="flex flex-wrap items-center gap-2">
        <span class="whitespace-nowrap text-base font-bold text-slate-900">{{ storeName }}</span>
        <slot name="status" />
      </div>
      <span v-if="price !== null" class="text-sm font-semibold text-slate-900">
        {{ formatCurrency(price) }}
      </span>
      <span v-else class="text-sm italic text-slate-400">Aucun prix</span>
    </div>
    <div v-if="$slots.default" class="p-3">
      <slot />
    </div>
  </section>
</template>
