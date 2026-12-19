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

    <!-- Centered, then raised by 64px (pb-32), like the login page -->
    <main class="flex-1 flex flex-col items-center justify-center pb-32 gap-4">
      <div
        class="flex size-16 items-center justify-center rounded-full bg-violet-100 text-violet-600"
      >
        <i class="oi oi-compass text-3xl"></i>
      </div>
      <h1 class="text-lg font-semibold text-slate-800">Page introuvable</h1>
      <!-- Rendered as the link itself: no button nested in a link -->
      <Button
        :as="RouterLink"
        :to="{ name: auth.isLoggedIn ? 'articles' : 'login' }"
        :label="auth.isLoggedIn ? 'Retour aux articles' : 'Retour à la connexion'"
      />
    </main>
  </div>
</template>
