<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { fmtDate, shortId } from '../utils/format'

const { t } = useI18n()
const items = ref<any[]>([])
const events = ref<any[]>([])
const filter = ref('')
const loading = ref(false)

const filtered = computed(() =>
  filter.value ? items.value.filter((d) => d.status === filter.value) : items.value,
)

async function load() {
  loading.value = true
  try {
    const [dev, sec] = await Promise.all([api.get('/devices'), api.get('/devices/security-events')])
    items.value = dev.data || []
    events.value = (sec.data || []).slice(0, 10)
  } finally {
    loading.value = false
  }
}

async function approve(id: string) {
  await api.post(`/devices/${id}/approve`)
  await load()
}
async function reject(id: string) {
  await api.post(`/devices/${id}/reject`, { notes: 'Rejected by admin' })
  await load()
}
async function revoke(id: string) {
  await api.post(`/devices/${id}/revoke`, { notes: 'Revoked by admin' })
  await load()
}

onMounted(load)
</script>

<template>
  <div class="space-y-6">
    <PageHeader title="Device security" subtitle="Approve bindings and review unauthorized attempts">
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
    </PageHeader>

    <div class="flex flex-wrap gap-2">
      <button class="btn-ghost !py-1.5" :class="!filter && 'ring-2 ring-teal-600/30'" @click="filter=''">All</button>
      <button class="btn-ghost !py-1.5" :class="filter==='Pending' && 'ring-2 ring-teal-600/30'" @click="filter='Pending'">{{ t('pending') }}</button>
      <button class="btn-ghost !py-1.5" :class="filter==='Active' && 'ring-2 ring-teal-600/30'" @click="filter='Active'">{{ t('active') }}</button>
      <button class="btn-ghost !py-1.5" :class="filter==='Revoked' && 'ring-2 ring-teal-600/30'" @click="filter='Revoked'">Revoked</button>
    </div>

    <div class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      <article v-for="d in filtered" :key="d.id" class="panel p-5 space-y-3">
        <div class="flex items-start justify-between gap-3">
          <div>
            <div class="font-display font-semibold text-lg">{{ d.model || 'Unknown device' }}</div>
            <div class="text-xs text-slate-500">{{ d.os_name || 'OS' }} · {{ shortId(d.id) }}</div>
          </div>
          <StatusBadge :status="d.status" />
        </div>
        <div class="text-sm text-slate-500">Employee: <span class="font-mono text-slate-800">{{ shortId(d.employee_id) }}</span></div>
        <div class="text-xs text-slate-500">Registered {{ fmtDate(d.registered_at_utc) }}</div>
        <div class="flex flex-wrap gap-2 pt-2">
          <button v-if="d.status==='Pending'" class="btn-success !py-1.5 !px-3 text-xs" @click="approve(d.id)">{{ t('approve') }}</button>
          <button v-if="d.status==='Pending'" class="btn-danger !py-1.5 !px-3 text-xs" @click="reject(d.id)">{{ t('reject') }}</button>
          <button v-if="d.status==='Active'" class="btn-danger !py-1.5 !px-3 text-xs" @click="revoke(d.id)">{{ t('revoke') }}</button>
        </div>
      </article>
      <div v-if="!loading && !filtered.length" class="panel p-8 text-slate-500 md:col-span-2 xl:col-span-3">{{ t('empty') }}</div>
    </div>

    <section class="table-wrap">
      <div class="px-4 py-3 border-b border-slate-200 font-display font-semibold">Security events</div>
      <table class="data-table">
        <thead>
          <tr><th>Type</th><th>Message</th><th>Employee</th><th>When</th></tr>
        </thead>
        <tbody>
          <tr v-for="e in events" :key="e.id">
            <td><StatusBadge :status="e.event_type" /></td>
            <td>{{ e.message }}</td>
            <td class="font-mono text-xs">{{ shortId(e.employee_id) }}</td>
            <td class="text-xs">{{ fmtDate(e.created_at_utc) }}</td>
          </tr>
          <tr v-if="!events.length"><td colspan="4" class="text-slate-500">{{ t('empty') }}</td></tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
