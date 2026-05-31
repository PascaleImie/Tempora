import { defineStore } from 'pinia'
import { reactive } from 'vue'
import { api } from '../api'
import { bus } from '../bus'

export const useModalStore = defineStore('modal', () => {
  const modal = reactive({
    open: false,
    id: null,
    date: null,
    heure_debut_matin: '',
    heure_fin_matin: '',
    heure_debut_aprem: '',
    heure_fin_soir: '',
    type_jour: 'TRAVAILLE',
    est_teletravail: false,
    error: null,
  })

  function openEdit(day) {
    modal.open = true
    modal.error = null
    modal.id = day.id || null
    modal.date = day.date
    modal.heure_debut_matin = day.heure_debut_matin || ''
    modal.heure_fin_matin = day.heure_fin_matin || ''
    modal.heure_debut_aprem = day.heure_debut_aprem || ''
    modal.heure_fin_soir = day.heure_fin_soir || ''
    modal.type_jour = day.type_jour || 'TRAVAILLE'
    modal.est_teletravail = day.est_teletravail || false
  }

  async function saveDay() {
    modal.error = null
    const payload = {
      date: modal.date,
      heure_debut_matin: modal.heure_debut_matin || null,
      heure_fin_matin: modal.heure_fin_matin || null,
      heure_debut_aprem: modal.heure_debut_aprem || null,
      heure_fin_soir: modal.heure_fin_soir || null,
      type_jour: modal.type_jour,
      est_teletravail: modal.est_teletravail,
    }
    try {
      if (modal.id) {
        await api('/workdays/' + modal.id + '/', { method: 'PUT', body: JSON.stringify(payload) })
      } else {
        await api('/workdays/', { method: 'POST', body: JSON.stringify(payload) })
      }
      modal.open = false
      bus.emit('day-changed')
    } catch (e) {
      modal.error = e.message
    }
  }

  async function deleteCurrent() {
    if (!modal.id) return
    if (!confirm('Supprimer la journée du ' + modal.date + ' ?')) return
    await api('/workdays/' + modal.id + '/', { method: 'DELETE' })
    modal.open = false
    bus.emit('day-changed')
  }

  async function deleteDay(day) {
    if (!day.id) return
    if (!confirm('Supprimer la journée du ' + day.date + ' ?')) return
    await api('/workdays/' + day.id + '/', { method: 'DELETE' })
    bus.emit('day-changed')
  }

  return { modal, openEdit, saveDay, deleteCurrent, deleteDay }
})
