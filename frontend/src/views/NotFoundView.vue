<script setup lang="ts">
import Button from 'openvue/button'
import { RouterLink } from 'vue-router'

import AppNav from '@/components/AppNav.vue'
import { useAuthStore } from '@/stores/auth'
// =============================================================================
// State
const auth = useAuthStore()
// =============================================================================
</script>

<template>
  <div class="h-screen flex flex-col">
    <!-- Logged in: the usual navigation, so the page is not a dead end -->
    <AppNav v-if="auth.isLoggedIn" />

    <!-- Same empty state as the other pages: centered, then raised by 64px (pb-32) -->
    <main class="flex-1 flex flex-col items-center justify-center pb-32 gap-3 text-slate-400">
      <i class="oi oi-compass text-4xl"></i>
      <span class="font-medium text-slate-600">Page introuvable</span>
      <!-- Rendered as the link itself: no button nested in a link -->
      <Button
        :as="RouterLink"
        :to="{ name: auth.isLoggedIn ? 'articles' : 'login' }"
        :label="auth.isLoggedIn ? 'Retour aux articles' : 'Retour à la connexion'"
        severity="secondary"
        outlined
        size="small"
        class="mt-2"
      />
    </main>
  </div>
</template>
