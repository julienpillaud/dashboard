<script setup lang="ts">
import Button from 'openvue/button'
import FloatLabel from 'openvue/floatlabel'
import InputText from 'openvue/inputtext'
import Message from 'openvue/message'
import Password from 'openvue/password'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await auth.login(email.value, password.value)
    router.push({ name: 'articles' })
  } catch (e) {
    console.error(e)
    error.value = 'Identifiants invalides'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <!-- Same vertical placement as the empty states: centered, then raised by 64px (pb-32) -->
  <div class="min-h-screen flex items-center justify-center px-4 pb-32 bg-slate-50">
    <form
      class="w-full max-w-sm flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      @submit.prevent="submit"
    >
      <h1 class="text-lg font-semibold text-slate-800">Connexion</h1>
      <FloatLabel variant="on">
        <InputText id="email" v-model="email" type="email" autocomplete="username" required fluid />
        <label for="email">Email</label>
      </FloatLabel>
      <FloatLabel variant="on">
        <Password
          inputId="password"
          v-model="password"
          :feedback="false"
          toggleMask
          fluid
          autocomplete="current-password"
          required
        />
        <label for="password">Mot de passe</label>
      </FloatLabel>
      <Message v-if="error" severity="error" :closable="false">{{ error }}</Message>
      <Button type="submit" label="Se connecter" :loading="loading" fluid class="mt-2" />
    </form>
  </div>
</template>
