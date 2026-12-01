<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'

const { t } = useI18n()
const items = ref<any[]>([])
const branches = ref<any[]>([])
const search = ref('')
const status = ref('')
const loading = ref(false)
const error = ref('')
const showForm = ref(false)
const form = ref({
  full_name: '',
  phone_number: '',
  employee_code: '',
  password: '',
  branch_id: '',
  hire_date: new Date().toISOString().slice(0, 10),
  notes: '',
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [emps, br] = await Promise.all([
      api.get('/employees', {
        params: { search: search.value || undefined, status: status.value || undefined, page_size: 50 },
      }),
      api.get('/branches'),
    ])
    items.value = emps.data.items || []
    branches.value = br.data || []
    if (!form.value.branch_id && branches.value[0]) form.value.branch_id = branches.value[0].id
  } catch (e: any) {
    error.value = e?.response?.data?.title || 'Failed to load'
  } finally {
    loading.value = false
  }
}

async function create() {
  const payload = {
    ...form.value,
    branch_id: form.value.branch_id || undefined,
  }
  await api.post('/employees', payload)
  showForm.value = false
  form.value = {
    full_name: '',
    phone_number: '',
    employee_code: '',
    password: '',
    branch_id: branches.value[0]?.id || '',
    hire_date: new Date().toISOString().slice(0, 10),
    notes: '',
  }
  await load()
}

async function setStatus(id: string, action: 'activate' | 'suspend') {
  await api.post(`/employees/${id}/${action}`)
  await load()
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="Employees" subtitle="Manage workforce profiles, status, and contact details">
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
      <button class="btn-primary" @click="showForm = !showForm">{{ showForm ? 'Close' : t('add') }}</button>
    </PageHeader>

    <div class="panel p-4 mb-4 grid gap-3 md:grid-cols-[1fr_180px_auto]">
      <input v-model="search" class="field" :placeholder="t('search')" @keyup.enter="load" />
      <select v-model="status" class="field" @change="load">
        <option value="">All statuses</option>
        <option value="Active">{{ t('active') }}</option>
        <option value="Suspended">{{ t('suspended') }}</option>
        <option value="Terminated">Terminated</option>
      </select>
      <button class="btn-ghost" @click="load">Filter</button>
    </div>

    <form v-if="showForm" class="panel p-5 mb-4 grid gap-3 md:grid-cols-2" @submit.prevent="create">
      <input v-model="form.full_name" class="field" placeholder="Full name" required />
      <input v-model="form.phone_number" class="field" placeholder="Phone +964…" required />
      <input v-model="form.employee_code" class="field" placeholder="Employee code" required />
      <input v-model="form.password" type="password" class="field" placeholder="Login password" minlength="8" required />
      <select v-model="form.branch_id" class="field">
        <option value="">No branch</option>
        <option v-for="b in branches" :key="b.id" :value="b.id">{{ b.code }} — {{ b.name_ar || b.name_en }}</option>
      </select>
      <input v-model="form.hire_date" type="date" class="field" required />
      <textarea v-model="form.notes" class="field md:col-span-2" rows="2" placeholder="Admin notes (optional)" />
      <div class="md:col-span-2 flex justify-end">
        <button class="btn-primary">{{ t('save') }}</button>
      </div>
    </form>

    <p v-if="error" class="mb-3 text-sm text-rose-600">{{ error }}</p>

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Code</th>
            <th>Name</th>
            <th>Phone</th>
            <th>{{ t('status') }}</th>
            <th>Hire date</th>
            <th>{{ t('actions') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="6">{{ t('loading') }}</td></tr>
          <tr v-for="e in items" :key="e.id">
            <td class="font-semibold">{{ e.employee_code }}</td>
            <td>
              <div class="font-medium">{{ e.full_name }}</div>
              <div class="text-xs text-slate-500 font-mono">{{ e.id.slice(0, 8) }}</div>
            </td>
            <td dir="ltr">{{ e.phone_number }}</td>
            <td><StatusBadge :status="e.status" /></td>
            <td>{{ e.hire_date }}</td>
            <td class="space-x-2 rtl:space-x-reverse">
              <button v-if="e.status !== 'Active'" class="btn-success !py-1 !px-2 text-xs" @click="setStatus(e.id, 'activate')">{{ t('activate') }}</button>
              <button v-if="e.status === 'Active'" class="btn-danger !py-1 !px-2 text-xs" @click="setStatus(e.id, 'suspend')">{{ t('suspend') }}</button>
            </td>
          </tr>
          <tr v-if="!loading && !items.length"><td colspan="6" class="text-slate-500">{{ t('empty') }}</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
