<!-- Page bar, under AppNav: what concerns the current page (tabs, store, actions).
     Mobile: tabs on the left and actions on the right, the center (store) on a second line
     under a thin separator, hidden when empty.
     md and up, minmax(0, 1fr): both sides keep the same width whatever their content,
     so the center never moves when a button appears or disappears. -->
<template>
  <div
    class="flex flex-wrap items-center gap-2 px-4 py-2 min-h-14 border-b border-slate-200 md:grid md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]"
  >
    <div class="flex items-center gap-2">
      <slot name="left" />
    </div>
    <div
      class="flex items-center gap-2 max-md:order-last max-md:basis-full max-md:pt-2 max-md:border-t max-md:border-slate-100 max-md:empty:hidden"
    >
      <slot name="center" />
    </div>
    <div class="ml-auto flex items-center justify-end gap-2">
      <slot name="right" />
    </div>
  </div>
</template>
