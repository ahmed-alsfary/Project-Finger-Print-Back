<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'

const { t } = useI18n()
const items = ref<any[]>([])
const branches = ref<any[]>([])
const settings = ref<any>(null)
const showForm = ref(false)
const error = ref('')
const form = ref({
  branch_id: '',
  name: '',
  latitude: 33.3152,
  longitude: 44.3661,
  radius_meters: 150,
  is_enabled: true,
})

async function load() {
  error.value = ''
  try {
    const [fences, br, st] = await Promise.all([
      api.get('/geofences'),
      api.get('/branches'),
      api.get('/settings'),
    ])
    items.value = fences.data || []
    branches.value = br.data || []
    settings.value = st.data
    if (!form.value.branch_id && branches.value[0]) form.value.branch_id = branches.value[0].id
  } catch (e: any) {
    error.value = e?.response?.data?.title || 'Failed to load geofences'
  }
}

async function toggleEnforced() {
  if (!settings.value) return
  const { data } = await api.patch('/settings', { geofence_enforced: !settings.value.geofence_enforced })
  settings.value = data
}

async function create() {
  await api.post('/geofences', form.value)
  showForm.value = false
  form.value = {
    branch_id: branches.value[0]?.id || '',
    name: '',
    latitude: 33.3152,
    longitude: 44.3661,
    radius_meters: 150,
    is_enabled: true,
  }
  await load()
}

async function createBranchQuick() {
  const code = prompt('Branch code (e.g. HQ)')
  if (!code) return
  const name = prompt('Branch name') || code
  await api.post('/branches', { code, name_ar: name, name_en: name })
  await load()
}

onMounted(load)
</script>

<template>
  <div class="space-y-6">
    <PageHeader title="Geofences" subtitle="Validate fingerprint punches against device GPS location">
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
      <button class="btn-ghost" @click="createBranchQuick">Add branch</button>
      <button class="btn-primary" @click="showForm = !showForm">{{ showForm ? 'Close' : t('add') }}</button>
    </PageHeader>

    <section class="panel p-5 flex flex-wrap items-center justify-between gap-3">
      <div>
        <div class="font-semibold">Location enforcement</div>
        <div class="text-sm text-slate-500">When enabled, check-in/out requires GPS inside an allowed radius</div>
      </div>
      <button class="btn-primary" @click="toggleEnforced">
        {{ settings?.geofence_enforced ? 'Enabled — click to disable' : 'Disabled — click to enable' }}
      </button>
    </section>

    <form v-if="showForm" class="panel p-5 grid gap-3 md:grid-cols-3" @submit.prevent="create">
      <select v-model="form.branch_id" class="field" required>
        <option disabled value="">Select branch</option>
        <option v-for="b in branches" :key="b.id" :value="b.id">{{ b.code }} — {{ b.name_ar || b.name_en }}</option>
      </select>
      <input v-model="form.name" class="field" placeholder="Fence name (e.g. Main gate)" required />
      <input v-model.number="form.radius_meters" type="number" min="20" class="field" placeholder="Radius meters" required />
      <input v-model.number="form.latitude" type="number" step="any" class="field" placeholder="Latitude" required />
      <input v-model.number="form.longitude" type="number" step="any" class="field" placeholder="Longitude" required />
      <label class="flex items-center gap-2 text-sm"><input v-model="form.is_enabled" type="checkbox" /> Enabled</label>
      <div class="md:col-span-3 flex justify-end"><button class="btn-primary">{{ t('save') }}</button></div>
    </form>

    <p v-if="error" class="text-sm text-rose-600">{{ error }}</p>

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Branch</th>
            <th>Lat / Lng</th>
            <th>Radius</th>
            <th>{{ t('status') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="g in items" :key="g.id">
            <td class="font-semibold">{{ g.name }}</td>
            <td class="font-mono text-xs">{{ g.branch_id?.slice(0, 8) }}</td>
            <td dir="ltr">{{ g.latitude }}, {{ g.longitude }}</td>
            <td>{{ g.radius_meters }} m</td>
            <td><StatusBadge :status="g.is_enabled ? 'Active' : 'Suspended'" /></td>
          </tr>
          <tr v-if="!items.length"><td colspan="5" class="text-slate-500">{{ t('empty') }}</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
