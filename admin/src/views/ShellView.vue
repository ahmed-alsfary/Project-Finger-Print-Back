<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'

const { t, locale } = useI18n()
const router = useRouter()
const route = useRoute()
const adminName = computed(() => localStorage.getItem('admin_name') || 'Admin')
const pageTitle = computed(() => {
  const map: Record<string, string> = {
    '/': t('dashboard'),
    '/employees': t('employees'),
    '/attendance': t('attendance'),
    '/devices': t('devices'),
    '/shifts': t('shifts'),
    '/geofences': t('geofences'),
    '/corrections': t('corrections'),
    '/reports': t('reports'),
  }
  return map[route.path] || t('app')
})

const links = computed(() => [
  { to: '/', label: t('dashboard'), icon: '◈' },
  { to: '/employees', label: t('employees'), icon: '◎' },
  { to: '/attendance', label: t('attendance'), icon: '◷' },
  { to: '/devices', label: t('devices'), icon: '▣' },
  { to: '/shifts', label: t('shifts'), icon: '⇄' },
  { to: '/geofences', label: t('geofences'), icon: '⌖' },
  { to: '/corrections', label: t('corrections'), icon: '✎' },
  { to: '/reports', label: t('reports'), icon: '▦' },
])

function logout() {
  localStorage.clear()
  router.push('/login')
}
</script>

<template>
  <div class="min-h-screen bg-mesh flex" :dir="locale === 'ar' ? 'rtl' : 'ltr'">
    <aside class="sticky top-0 hidden md:flex h-screen w-64 flex-col bg-slate-950 text-white p-4">
      <div class="mb-8 px-2">
        <div class="font-display text-lg font-bold tracking-tight">{{ t('app') }}</div>
        <div class="text-xs text-slate-400 mt-1">{{ t('tagline') }}</div>
      </div>
      <nav class="space-y-1 flex-1">
        <router-link v-for="l in links" :key="l.to" :to="l.to" class="nav-link">
          <span class="text-teal-400 w-5 text-center">{{ l.icon }}</span>
          <span>{{ l.label }}</span>
        </router-link>
      </nav>
      <div class="mt-auto space-y-2 border-t border-white/10 pt-4">
        <button class="nav-link w-full" @click="locale = locale === 'ar' ? 'en' : 'ar'">
          <span>文A</span><span>{{ t('language') }}</span>
        </button>
        <button class="nav-link w-full text-rose-300 hover:text-rose-200" @click="logout">
          <span>⎋</span><span>{{ t('logout') }}</span>
        </button>
      </div>
    </aside>

    <div class="flex-1 min-w-0">
      <header class="sticky top-0 z-20 border-b border-slate-200/80 bg-white/75 backdrop-blur-md">
        <div class="flex items-center justify-between gap-4 px-4 py-3 md:px-8">
          <div>
            <div class="text-xs font-semibold uppercase tracking-wider text-slate-500">{{ t('app') }}</div>
            <div class="font-display text-lg font-semibold text-slate-900">{{ pageTitle }}</div>
          </div>
          <div class="flex items-center gap-3">
            <div class="hidden sm:block text-end">
              <div class="text-sm font-semibold">{{ adminName }}</div>
              <div class="text-xs text-slate-500">{{ t('signedInAs') }}</div>
            </div>
            <div class="h-10 w-10 rounded-full bg-teal-700/15 text-teal-800 grid place-items-center font-bold ring-2 ring-teal-700/20">
              {{ adminName.slice(0, 1).toUpperCase() }}
            </div>
          </div>
        </div>
        <div class="md:hidden flex gap-1 overflow-x-auto px-3 pb-3">
          <router-link v-for="l in links" :key="l.to" :to="l.to" class="whitespace-nowrap rounded-full bg-white px-3 py-1.5 text-xs font-semibold ring-1 ring-slate-200">
            {{ l.label }}
          </router-link>
        </div>
      </header>
      <main class="p-4 md:p-8">
        <router-view />
      </main>
    </div>
  </div>
</template>
