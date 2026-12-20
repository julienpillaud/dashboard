<script setup lang="ts">
// Covers the whole page and blocks every interaction during a long action
defineProps<{
  message: string
}>()
</script>

<template>
  <div
    class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-[2px]"
  >
    <div class="flex flex-col items-center gap-5 rounded-2xl bg-white px-12 py-9 shadow-2xl">
      <span
        class="flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-indigo-500 shadow-lg shadow-violet-500/40"
      >
        <i class="oi oi-sync animate-spin text-3xl text-white" />
      </span>
      <span class="text-base font-semibold text-slate-800">{{ message }}</span>
    </div>
  </div>
</template>
