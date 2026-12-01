<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { api } from '../api'

const { t, locale } = useI18n()
const router = useRouter()
const email = ref('admin@finger-rumadi.cmfsa-iq.com')
const password = ref('ChangeMeAdmin123!')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const { data } = await api.post('/auth/admin/login', {
      email_or_phone: email.value,
      password: password.value,
    })
    localStorage.setItem('access_token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)
    localStorage.setItem('admin_name', data.user?.full_name || 'Admin')
    router.push('/')
  } catch (e: any) {
    error.value = e?.response?.data?.title || 'Login failed'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-login grid lg:grid-cols-2" :dir="locale === 'ar' ? 'rtl' : 'ltr'">
    <section class="relative hidden lg:flex flex-col justify-between p-12 text-white overflow-hidden">
      <div class="absolute inset-0 opacity-40" style="background-image:url('data:image/svg+xml,%3Csvg width=\\'60\\' height=\\'60\\' viewBox=\\'0 0 60 60\\' xmlns=\\'http://www.w3.org/2000/svg\\'%3E%3Cg fill=\\'none\\' fill-rule=\\'evenodd\\'%3E%3Cg fill=\\'%23ffffff\\' fill-opacity=\\'0.06\\'%3E%3Cpath d=\\'M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z\\'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E')" />
      <div class="relative">
        <div class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold ring-1 ring-white/15">
          <span class="h-2 w-2 rounded-full bg-teal-400 animate-pulse" />
          Live workforce platform
        </div>
        <h1 class="mt-8 font-display text-5xl font-bold leading-tight">{{ t('app') }}</h1>
        <p class="mt-4 max-w-md text-lg text-slate-300">{{ t('tagline') }}</p>
      </div>
      <ul class="relative space-y-3 text-sm text-slate-300">
        <li class="flex gap-2"><span class="text-teal-400">✓</span> Device-bound attendance security</li>
        <li class="flex gap-2"><span class="text-teal-400">✓</span> Shift-aware late & overtime rules</li>
        <li class="flex gap-2"><span class="text-teal-400">✓</span> Real-time monitoring & audit trail</li>
      </ul>
    </section>

    <section class="flex items-center justify-center p-6 sm:p-10">
      <form class="w-full max-w-md panel p-8 sm:p-10 space-y-5" @submit.prevent="submit">
        <div>
          <div class="font-display text-xs font-bold uppercase tracking-[0.2em] text-teal-700">Admin</div>
          <h2 class="mt-2 font-display text-3xl font-bold text-slate-900">{{ t('welcomeBack') }}</h2>
          <p class="mt-1 text-sm text-slate-500">{{ t('loginHint') }}</p>
        </div>

        <label class="block space-y-1.5">
          <span class="text-xs font-semibold text-slate-500">{{ t('email') }}</span>
          <input v-model="email" class="field" autocomplete="username" required />
        </label>
        <label class="block space-y-1.5">
          <span class="text-xs font-semibold text-slate-500">{{ t('password') }}</span>
          <input v-model="password" type="password" class="field" autocomplete="current-password" required />
        </label>

        <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700 ring-1 ring-rose-100">{{ error }}</p>

        <button class="btn-primary w-full" :disabled="loading">
          {{ loading ? t('loading') : t('login') }}
        </button>

        <div class="flex items-center justify-between text-sm text-slate-500">
          <button type="button" class="hover:text-teal-700" @click="locale = locale === 'ar' ? 'en' : 'ar'">
            {{ t('language') }}: {{ locale.toUpperCase() }}
          </button>
          <span class="text-xs">v0.2</span>
        </div>
      </form>
    </section>
  </div>
</template>
