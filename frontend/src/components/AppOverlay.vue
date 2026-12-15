<script setup lang="ts">
import ProgressSpinner from 'openvue/progressspinner'

// Covers the whole page and blocks every interaction during a long action
defineProps<{
  message: string
}>()

// The spinner cycles through 4 colors by default: use the theme color for all of them
const SPINNER_TOKENS = {
  root: {
    colorOne: '{primary.color}',
    colorTwo: '{primary.color}',
    colorThree: '{primary.color}',
    colorFour: '{primary.color}',
  },
}
</script>

<template>
  <div class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30">
    <div class="flex flex-col items-center gap-4 rounded-xl bg-white px-10 py-8 shadow-sm">
      <ProgressSpinner strokeWidth="4" style="width: 3rem; height: 3rem" :dt="SPINNER_TOKENS" />
      <span class="font-medium text-slate-700">{{ message }}</span>
    </div>
  </div>
</template>
