<!-- Page bar, under AppNav: what concerns the current page (tabs, store, actions).
     minmax(0, 1fr): both sides keep the same width whatever their content,
     so the center never moves when a button appears or disappears. -->
<template>
  <div
    class="grid grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-4 px-6 h-14 border-b border-slate-200"
  >
    <div class="flex items-center gap-2">
      <slot name="left" />
    </div>
    <div class="flex items-center gap-2">
      <slot name="center" />
    </div>
    <div class="flex items-center justify-end gap-2">
      <slot name="right" />
    </div>
  </div>
</template>
