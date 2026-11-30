<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatCard from '../components/StatCard.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { fmtDate, shortId } from '../utils/format'

const { t } = useI18n()
const data = ref<any>(null)
const attendance = ref<any[]>([])
const devices = ref<any[]>([])
const loading = ref(true)
const error = ref('')

const cards = computed(() => {
  const d = data.value || {}
  return [
    { label: t('totalEmployees'), value: d.total_employees ?? 0, accent: 'bg-sky-400', hint: 'All registered staff' },
    { label: t('workingNow'), value: d.currently_working ?? 0, accent: 'bg-teal-400', hint: 'Checked in, not out' },
    { label: t('lateToday'), value: d.late_today ?? 0, accent: 'bg-amber-400', hint: 'After grace period' },
    { label: t('pendingDevices'), value: d.pending_devices ?? 0, accent: 'bg-violet-400', hint: 'Awaiting approval' },
    { label: t('unauthorized'), value: d.unauthorized_device_attempts ?? 0, accent: 'bg-rose-400', hint: 'Security events' },
    { label: t('notCheckedOut'), value: d.not_checked_out ?? 0, accent: 'bg-cyan-400', hint: 'Open sessions' },
  ]
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [ov, att, dev] = await Promise.all([
      api.get('/dashboard/overview'),
      api.get('/attendance'),
      api.get('/devices'),
    ])
    data.value = ov.data
    attendance.value = (att.data || []).slice(0, 8)
    devices.value = (dev.data || []).slice(0, 6)
  } catch (e: any) {
    error.value = e?.response?.data?.title || 'Failed to load dashboard'
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader :title="t('overview')" :subtitle="t('overviewSub')">
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
    </PageHeader>

    <p v-if="error" class="mb-4 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-slate-500">{{ t('loading') }}</p>

    <div v-else class="space-y-6">
      <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <StatCard v-for="c in cards" :key="c.label" v-bind="c" />
      </div>

      <div class="grid gap-6 xl:grid-cols-2">
        <section class="table-wrap">
          <div class="flex items-center justify-between px-4 py-3 border-b border-slate-200">
            <h2 class="font-display font-semibold">{{ t('attendance') }}</h2>
            <router-link to="/attendance" class="text-xs font-semibold text-teal-700">View all</router-link>
          </div>
          <table class="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Employee</th>
                <th>{{ t('status') }}</th>
                <th>Late</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in attendance" :key="r.id">
                <td>{{ r.work_date }}</td>
                <td class="font-mono text-xs">{{ shortId(r.employee_id) }}</td>
                <td><StatusBadge :status="r.status" /></td>
                <td>{{ r.late_minutes }}m</td>
              </tr>
              <tr v-if="!attendance.length"><td colspan="4" class="text-slate-500">{{ t('empty') }}</td></tr>
            </tbody>
          </table>
        </section>

        <section class="table-wrap">
          <div class="flex items-center justify-between px-4 py-3 border-b border-slate-200">
            <h2 class="font-display font-semibold">{{ t('devices') }}</h2>
            <router-link to="/devices" class="text-xs font-semibold text-teal-700">Manage</router-link>
          </div>
          <table class="data-table">
            <thead>
              <tr>
                <th>Model</th>
                <th>Employee</th>
                <th>{{ t('status') }}</th>
                <th>Registered</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="d in devices" :key="d.id">
                <td>{{ d.model || shortId(d.id) }}</td>
                <td class="font-mono text-xs">{{ shortId(d.employee_id) }}</td>
                <td><StatusBadge :status="d.status" /></td>
                <td class="text-xs text-slate-500">{{ fmtDate(d.registered_at_utc) }}</td>
              </tr>
              <tr v-if="!devices.length"><td colspan="4" class="text-slate-500">{{ t('empty') }}</td></tr>
            </tbody>
          </table>
        </section>
      </div>
    </div>
  </div>
</template>
