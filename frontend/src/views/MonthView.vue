<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { bus } from '../bus'
import { useModalStore } from '../stores/modal'
import { useFormatters } from '../composables/useFormatters'
import { months } from '../composables/useFormatters'

const modalStore = useModalStore()
const { formatHours, formatDate, typeBadgeClass, typeLabel, ecartBadgeClass } = useFormatters()

const today = new Date()
const monthYear = ref(today.getFullYear())
const monthMonth = ref(today.getMonth() + 1)
const years = Array.from({ length: 5 }, (_, i) => today.getFullYear() - 2 + i)
const monthReport = ref(null)
const monthDays = ref([])
const todayStr = today.toISOString().split('T')[0]

function monthName(m) {
  return months.find(x => x.v === m)?.l || ''
}

async function loadMonth() {
  const [report, days] = await Promise.all([
    api(`/monthly-report/?year=${monthYear.value}&month=${monthMonth.value}`),
    api(`/workdays/?year=${monthYear.value}&month=${monthMonth.value}`),
  ])
  monthReport.value = report
  monthDays.value = days
}

async function onDayChanged() {
  await loadMonth()
}

onMounted(async () => {
  await loadMonth()
  bus.on('day-changed', onDayChanged)
})

onUnmounted(() => {
  bus.off('day-changed', onDayChanged)
})
</script>

<template>
  <div>
    <div class="d-flex align-items-center justify-content-between mb-3">
      <h5 class="mb-0 fw-bold">Rapport mensuel</h5>
      <div class="d-flex gap-2 align-items-center">
        <select class="form-select form-select-sm" style="width:130px" v-model="monthYear" @change="loadMonth">
          <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
        </select>
        <select class="form-select form-select-sm" style="width:130px" v-model="monthMonth" @change="loadMonth">
          <option v-for="m in months" :key="m.v" :value="m.v">{{ m.l }}</option>
        </select>
      </div>
    </div>

    <div class="stat-row mb-4" v-if="monthReport">
      <div class="stat-box">
        <div class="label">Heures travaillées</div>
        <div class="val">{{ formatHours(monthReport.total_heures_travaillees) }}</div>
      </div>
      <div class="stat-box">
        <div class="label">Jours CP</div>
        <div class="val">{{ monthReport.jours_cp }}j</div>
      </div>
      <div class="stat-box">
        <div class="label">Jours RTT</div>
        <div class="val">{{ monthReport.jours_rtt }}j</div>
      </div>
      <div class="stat-box">
        <div class="label">Récupération</div>
        <div class="val">{{ monthReport.jours_recup }}j</div>
      </div>
      <div class="stat-box">
        <div class="label">Cumul écart</div>
        <div class="val" :class="monthReport.cumul_ecart >= 0 ? 'text-success' : 'text-danger'">
          {{ formatHours(monthReport.cumul_ecart) }}
        </div>
      </div>
      <div class="stat-box">
        <div class="label">Heures > 8h/j</div>
        <div class="val">{{ formatHours(monthReport.heures_sup_8h) }}</div>
      </div>
      <div class="stat-box">
        <div class="label"><i class="bi bi-ticket-perforated me-1"></i>Tickets restaurant</div>
        <div class="val">{{ monthReport.tickets_restaurant }}</div>
      </div>
    </div>

    <!-- Plafond mensuel -->
    <div class="card mb-4" v-if="monthReport">
      <div class="card-header bg-white d-flex align-items-center gap-2">
        <i class="bi bi-hourglass-bottom text-warning"></i>
        Plafond mensuel des heures — report en fin de mois
      </div>
      <div class="card-body">
        <div class="stat-row">
          <div class="stat-box">
            <div class="label">Solde en fin de mois</div>
            <div class="val" :class="monthReport.solde_fin_mois >= 0 ? 'text-success' : 'text-danger'">
              {{ formatHours(monthReport.solde_fin_mois) }}
            </div>
          </div>
          <div class="stat-box">
            <div class="label">Reporté au mois suivant</div>
            <div class="val text-primary">{{ formatHours(monthReport.solde_reporte) }}</div>
            <div class="text-muted" style="font-size:.75rem">Plafonné à 8h max</div>
          </div>
          <div class="stat-box" :class="monthReport.heures_perdues > 0 ? 'border border-danger' : ''">
            <div class="label" :class="monthReport.heures_perdues > 0 ? 'text-danger' : ''">
              <i v-if="monthReport.heures_perdues > 0" class="bi bi-exclamation-triangle-fill me-1"></i>
              Heures perdues
            </div>
            <div class="val" :class="monthReport.heures_perdues > 0 ? 'text-danger' : 'text-muted'">
              {{ monthReport.heures_perdues > 0 ? formatHours(monthReport.heures_perdues) : '—' }}
            </div>
            <div v-if="monthReport.heures_perdues > 0" class="text-danger" style="font-size:.75rem">
              Non récupérées avant fin de mois
            </div>
          </div>
        </div>
        <div v-if="monthReport.heures_perdues > 0" class="alert alert-danger py-2 mt-3 mb-0">
          <i class="bi bi-exclamation-triangle-fill me-1"></i>
          <strong>{{ formatHours(monthReport.heures_perdues) }}</strong> ont été perdues ce mois-ci
          car le solde dépassait le plafond de 8h sans récupération posée.
        </div>
        <div v-else-if="monthReport.solde_fin_mois > 0 && monthReport.solde_fin_mois <= 8" class="alert alert-success py-2 mt-3 mb-0">
          <i class="bi bi-check-circle-fill me-1"></i>
          Solde dans les limites — <strong>{{ formatHours(monthReport.solde_reporte) }}</strong> reportées au mois suivant.
        </div>
      </div>
    </div>

    <!-- Détail journalier -->
    <div class="card">
      <div class="card-header bg-white">Détail journalier — {{ monthName(monthMonth) }} {{ monthYear }}</div>
      <div class="card-body p-0">
        <table class="table table-sm table-hover mb-0">
          <thead class="table-light">
            <tr>
              <th>Date</th>
              <th>Type</th>
              <th>Début matin</th>
              <th>Fin matin</th>
              <th>Début AM</th>
              <th>Fin soir</th>
              <th>Total</th>
              <th>Écart</th>
              <th>TT</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="day in monthDays" :key="day.date"
                class="day-row"
                :class="{'day-today': day.date === todayStr}"
                @click="modalStore.openEdit(day)">
              <td>{{ formatDate(day.date) }}</td>
              <td><span class="badge" :class="typeBadgeClass(day.type_jour)">{{ typeLabel(day.type_jour) }}</span></td>
              <td>{{ day.heure_debut_matin || '—' }}</td>
              <td>{{ day.heure_fin_matin || '—' }}</td>
              <td>{{ day.heure_debut_aprem || '—' }}</td>
              <td>{{ day.heure_fin_soir || '—' }}</td>
              <td>
                {{ day.temps_travaille ? formatHours(day.temps_travaille) : '—' }}
                <i v-if="day.pause_ajustee" class="bi bi-clock-history text-warning ms-1"
                   :title="'Pause midi ' + day.pause_midi + 'mn < 45mn — plafonnée à 45mn'" style="cursor:help"></i>
              </td>
              <td>
                <span class="badge rounded-pill" :class="ecartBadgeClass(day.ecart)">
                  {{ day.ecart !== 0 ? formatHours(day.ecart) : '—' }}
                </span>
              </td>
              <td><i v-if="day.est_teletravail" class="bi bi-house-heart-fill text-primary"></i></td>
            </tr>
            <tr v-if="monthDays.length === 0">
              <td colspan="9" class="text-center text-muted py-3">Aucune journée saisie ce mois</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
