<script setup lang="ts">
import Button from 'openvue/button'
import Menu from 'openvue/menu'
import type { MenuItem } from 'openvue/menuitem'
import { useTemplateRef } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const links = [
  { name: 'articles', label: 'Articles' },
  { name: 'inventories', label: 'Inventaires' },
  { name: 'labels', label: 'Étiquettes' },
]

const menu = useTemplateRef('menu')

const menuItems: MenuItem[] = []
for (const link of links) {
  menuItems.push({ label: link.label, command: () => router.push({ name: link.name }) })
}

function toggleMenu(event: Event) {
  menu.value?.toggle(event)
}
</script>

<template>
  <!-- Mobile: burger menu for the links, the center (search) takes the rest of the line.
       md and up, minmax(0, 1fr): both sides keep the same width whatever their content,
       so the center never moves or shrinks -->
  <nav
    class="flex items-center gap-2 bg-slate-100 shadow-sm px-4 h-16 md:grid md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]"
  >
    <div class="md:hidden">
      <Button icon="oi oi-bars" severity="secondary" text @click="toggleMenu" />
      <Menu ref="menu" :model="menuItems" popup />
    </div>
    <div class="hidden md:flex gap-1">
      <RouterLink
        v-for="link in links"
        :key="link.name"
        :to="{ name: link.name }"
        class="px-3 py-1.5 rounded-md text-sm font-medium"
        :class="
          route.name === link.name
            ? 'bg-white text-violet-700 shadow-sm'
            : 'text-slate-600 hover:bg-slate-200'
        "
      >
        {{ link.label }}
      </RouterLink>
    </div>
    <div class="flex-1 min-w-0">
      <slot name="center" />
    </div>
    <!-- Free for app-level items later (logout…): page actions go in AppToolbar -->
    <div class="hidden md:block"></div>
  </nav>
</template>
