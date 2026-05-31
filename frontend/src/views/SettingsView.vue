<script setup>
import { ref, reactive, onMounted } from 'vue'
import { api } from '../api'
import { useFormatters } from '../composables/useFormatters'
import { months } from '../composables/useFormatters'

const { formatHours } = useFormatters()

const today = new Date()
const contractForm = reactive({ heures_contractuelles_par_jour: 7.6, solde_conges_payes: 0, solde_rtt: 0 })
const contractSaved = ref(false)
const riForm = reactive({ annee: today.getFullYear(), mois: today.getMonth() + 1, solde: 0 })
const reportInitiaux = ref([])
const reportInitialMsg = ref(null)

function monthName(m) {
  return months.find(x => x.v === m)?.l || ''
}

async function loadContract() {
  const c = await api('/contracts/current/')
  Object.assign(contractForm, c)
}

async function saveContract() {
  await api('/contracts/current/', { method: 'PUT', body: JSON.stringify(contractForm) })
  contractSaved.value = true
  setTimeout(() => { contractSaved.value = false }, 2000)
}

async function loadReportInitiaux() {
  reportInitiaux.value = await api('/reports-initiaux/')
}

async function saveReportInitial() {
  reportInitialMsg.value = null
  try {
    const existing = reportInitiaux.value.find(r => r.annee === riForm.annee && r.mois === riForm.mois)
    if (existing) {
      await api(`/reports-initiaux/${existing.id}/`, { method: 'PUT', body: JSON.stringify(riForm) })
    } else {
      await api('/reports-initiaux/', { method: 'POST', body: JSON.stringify(riForm) })
    }
    reportInitialMsg.value = { ok: true, text: `Report de ${monthName(riForm.mois)} ${riForm.annee} forcé à ${riForm.solde}h.` }
    await loadReportInitiaux()
  } catch (e) {
    reportInitialMsg.value = { ok: false, text: 'Erreur : ' + e.message }
  }
  setTimeout(() => { reportInitialMsg.value = null }, 4000)
}

async function deleteReportInitial() {
  reportInitialMsg.value = null
  const existing = reportInitiaux.value.find(r => r.annee === riForm.annee && r.mois === riForm.mois)
  if (!existing) {
    reportInitialMsg.value = { ok: false, text: 'Aucun override pour ce mois.' }
    return
  }
  await deleteReportInitialById(existing.id)
}

async function deleteReportInitialById(id) {
  await api(`/reports-initiaux/${id}/`, { method: 'DELETE' })
  await loadReportInitiaux()
  reportInitialMsg.value = { ok: true, text: 'Override supprimé.' }
  setTimeout(() => { reportInitialMsg.value = null }, 3000)
}

onMounted(async () => {
  await loadContract()
  await loadReportInitiaux()
})
</script>

<template>
  <div>
    <h5 class="mb-3 fw-bold">Paramètres contrat</h5>

    <div class="card" style="max-width:480px">
      <div class="card-body">
        <div v-if="contractSaved" class="alert alert-success py-2 mb-3">Enregistré !</div>
        <div class="mb-3">
          <label class="form-label fw-semibold">Heures contractuelles / jour</label>
          <div class="input-group" style="width:200px">
            <input type="number" class="form-control" step="0.1" min="1" max="12"
                   v-model="contractForm.heures_contractuelles_par_jour" />
            <span class="input-group-text">h</span>
          </div>
          <small class="text-muted">Défaut : 7.6h (7h36)</small>
        </div>
        <div class="mb-3">
          <label class="form-label fw-semibold">Solde congés payés</label>
          <div class="input-group" style="width:200px">
            <input type="number" class="form-control" step="0.5" min="0"
                   v-model="contractForm.solde_conges_payes" />
            <span class="input-group-text">jours</span>
          </div>
        </div>
        <div class="mb-3">
          <label class="form-label fw-semibold">Solde RTT</label>
          <div class="input-group" style="width:200px">
            <input type="number" class="form-control" step="0.5" min="0"
                   v-model="contractForm.solde_rtt" />
            <span class="input-group-text">jours</span>
          </div>
        </div>
        <button class="btn btn-primary" @click="saveContract">
          <i class="bi bi-floppy me-1"></i>Enregistrer
        </button>
      </div>
    </div>

    <!-- Reports initiaux -->
    <h6 class="mt-4 mb-2 fw-bold">Reports initiaux de mois</h6>
    <p class="text-muted mb-3" style="font-size:.85rem">
      Permet de forcer le solde de départ d'un mois (ex : initialisation en cours d'année).
      Prioritaire sur le calcul automatique. Plafonné à 8h.
    </p>
    <div class="card" style="max-width:480px">
      <div class="card-body">
        <div v-if="reportInitialMsg" class="alert py-2 mb-3" :class="reportInitialMsg.ok ? 'alert-success' : 'alert-danger'">
          {{ reportInitialMsg.text }}
        </div>
        <div class="row g-2 mb-3">
          <div class="col-4">
            <label class="form-label small mb-1">Année</label>
            <input type="number" class="form-control form-control-sm" v-model.number="riForm.annee" min="2020" max="2099" />
          </div>
          <div class="col-4">
            <label class="form-label small mb-1">Mois</label>
            <select class="form-select form-select-sm" v-model.number="riForm.mois">
              <option v-for="m in months" :key="m.v" :value="m.v">{{ m.l }}</option>
            </select>
          </div>
          <div class="col-4">
            <label class="form-label small mb-1">Solde (h)</label>
            <input type="number" class="form-control form-control-sm" v-model.number="riForm.solde" step="0.25" min="-50" max="8" />
          </div>
        </div>
        <div class="d-flex gap-2">
          <button class="btn btn-sm btn-primary" @click="saveReportInitial">
            <i class="bi bi-floppy me-1"></i>Forcer le report
          </button>
          <button class="btn btn-sm btn-outline-danger" @click="deleteReportInitial">
            <i class="bi bi-trash3 me-1"></i>Supprimer l'override
          </button>
        </div>

        <div class="mt-3" v-if="reportInitiaux.length">
          <div class="section-title mt-2">Reports forcés existants</div>
          <table class="table table-sm mb-0">
            <thead class="table-light">
              <tr><th>Mois</th><th>Solde forcé</th><th></th></tr>
            </thead>
            <tbody>
              <tr v-for="r in reportInitiaux" :key="r.id">
                <td>{{ monthName(r.mois) }} {{ r.annee }}</td>
                <td><strong>{{ formatHours(r.solde) }}</strong></td>
                <td>
                  <button class="btn btn-sm btn-link text-danger p-0" @click="deleteReportInitialById(r.id)">
                    <i class="bi bi-trash3"></i>
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>
