<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import StatusBadge from '../components/StatusBadge.vue'

const { t } = useI18n()
const items = ref<any[]>([])
const employees = ref<any[]>([])
const showForm = ref(false)
const form = ref({
  name: 'Morning',
  code: '',
  start_time: '08:00:00',
  end_time: '16:00:00',
  grace_period_minutes: 10,
  early_check_in_window_minutes: 30,
  break_duration_minutes: 60,
  is_overnight: false,
  applicable_days: '0,1,2,3,4',
  status: 'Active',
})
const assign = ref({ shift_id: '', employee_id: '', effective_from: new Date().toISOString().slice(0, 10) })

async function load() {
  const [shifts, emps] = await Promise.all([api.get('/shifts'), api.get('/employees', { params: { page_size: 100 } })])
  items.value = shifts.data || []
  employees.value = emps.data.items || []
  if (!assign.value.shift_id && items.value[0]) assign.value.shift_id = items.value[0].id
}

async function create() {
  await api.post('/shifts', form.value)
  showForm.value = false
  await load()
}

async function assignShift() {
  await api.post('/shifts/assign', {
    shift_id: assign.value.shift_id,
    employee_ids: [assign.value.employee_id],
    effective_from: assign.value.effective_from,
    priority: 20,
  })
  alert('Shift assigned')
}

onMounted(load)
</script>

<template>
  <div class="space-y-6">
    <PageHeader title="Shift management" subtitle="Configure working hours, grace periods, and assignments">
      <button class="btn-ghost" @click="load">{{ t('refresh') }}</button>
      <button class="btn-primary" @click="showForm = !showForm">{{ showForm ? 'Close' : t('add') }}</button>
    </PageHeader>

    <form v-if="showForm" class="panel p-5 grid gap-3 md:grid-cols-3" @submit.prevent="create">
      <input v-model="form.name" class="field" placeholder="Shift name" required />
      <input v-model="form.code" class="field" placeholder="Unique code" required />
      <label class="flex items-center gap-2 text-sm"><input v-model="form.is_overnight" type="checkbox" /> Overnight</label>
      <input v-model="form.start_time" class="field" placeholder="Start HH:MM:SS" required />
      <input v-model="form.end_time" class="field" placeholder="End HH:MM:SS" required />
      <input v-model.number="form.grace_period_minutes" type="number" class="field" placeholder="Grace minutes" />
      <input v-model.number="form.early_check_in_window_minutes" type="number" class="field" placeholder="Early window" />
      <input v-model.number="form.break_duration_minutes" type="number" class="field" placeholder="Break minutes" />
      <input v-model="form.applicable_days" class="field" placeholder="Days 0=Mon … 6=Sun" />
      <div class="md:col-span-3 flex justify-end"><button class="btn-primary">{{ t('save') }}</button></div>
    </form>

    <section class="panel p-5 grid gap-3 md:grid-cols-4 items-end">
      <div>
        <div class="text-xs font-semibold text-slate-500 mb-1">Shift</div>
        <select v-model="assign.shift_id" class="field">
          <option v-for="s in items" :key="s.id" :value="s.id">{{ s.code }} — {{ s.name }}</option>
        </select>
      </div>
      <div>
        <div class="text-xs font-semibold text-slate-500 mb-1">Employee</div>
        <select v-model="assign.employee_id" class="field">
          <option disabled value="">Select employee</option>
          <option v-for="e in employees" :key="e.id" :value="e.id">{{ e.employee_code }} — {{ e.full_name }}</option>
        </select>
      </div>
      <div>
        <div class="text-xs font-semibold text-slate-500 mb-1">Effective from</div>
        <input v-model="assign.effective_from" type="date" class="field" />
      </div>
      <button class="btn-primary" :disabled="!assign.employee_id" @click="assignShift">Assign shift</button>
    </section>

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Code</th>
            <th>Name</th>
            <th>Time</th>
            <th>Overnight</th>
            <th>{{ t('status') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in items" :key="s.id">
            <td class="font-semibold">{{ s.code }}</td>
            <td>{{ s.name }}</td>
            <td dir="ltr">{{ s.start_time }} → {{ s.end_time }}</td>
            <td>{{ s.is_overnight ? 'Yes' : 'No' }}</td>
            <td><StatusBadge :status="s.status" /></td>
          </tr>
          <tr v-if="!items.length"><td colspan="5" class="text-slate-500">{{ t('empty') }}</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
