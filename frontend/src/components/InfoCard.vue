<script setup lang="ts">
// Small card of the side panels: an icon in a violet circle, a label, then its value
defineProps<{
  icon: string
  label: string
}>()
</script>

<template>
  <div
    class="flex items-center gap-1.5 rounded-md border border-slate-100 bg-linear-to-b from-[#fafaff] to-slate-50 px-2 py-2"
  >
    <span
      class="flex size-6 shrink-0 items-center justify-center rounded-full bg-violet-100 text-violet-600"
    >
      <i :class="['oi', icon, 'text-xs']" />
    </span>
    <div class="flex min-w-0 flex-col">
      <span class="text-[10px] uppercase tracking-wide text-slate-400">{{ label }}</span>
      <span
        class="flex min-h-5 items-center whitespace-nowrap text-[13px] font-medium text-slate-800"
      >
        <slot />
      </span>
    </div>
  </div>
</template>
