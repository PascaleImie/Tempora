export const months = [
  { v: 1, l: 'Janvier' }, { v: 2, l: 'Février' }, { v: 3, l: 'Mars' },
  { v: 4, l: 'Avril' }, { v: 5, l: 'Mai' }, { v: 6, l: 'Juin' },
  { v: 7, l: 'Juillet' }, { v: 8, l: 'Août' }, { v: 9, l: 'Septembre' },
  { v: 10, l: 'Octobre' }, { v: 11, l: 'Novembre' }, { v: 12, l: 'Décembre' },
]

export const typeChoices = [
  { value: 'TRAVAILLE', label: 'Travaillé' },
  { value: 'CP', label: 'CP' },
  { value: 'DEMI_CP_MATIN', label: '½ CP matin' },
  { value: 'DEMI_CP_APREM', label: '½ CP AM' },
  { value: 'RTT', label: 'RTT' },
  { value: 'RECUP', label: 'Récup' },
  { value: 'DEMI_RECUP', label: '½ Récup' },
  { value: 'FORMATION', label: 'Formation' },
  { value: 'FERIE', label: 'Férié' },
]

export function useFormatters() {
  function formatHours(h) {
    if (h === null || h === undefined) return '—'
    const val = parseFloat(h)
    const sign = val < 0 ? '-' : val > 0 ? '+' : ''
    const abs = Math.abs(val)
    const hh = Math.floor(abs)
    const mm = Math.round((abs - hh) * 60)
    return sign + hh + 'h' + String(mm).padStart(2, '0')
  }

  function formatDate(d) {
    if (!d) return ''
    const [y, m, day] = d.split('-')
    return `${day}/${m}/${y}`
  }

  function formatDateLong(d) {
    if (!d) return ''
    return new Date(d + 'T12:00:00').toLocaleDateString('fr-FR', {
      weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
    })
  }

  function formatDayName(d) {
    if (!d) return ''
    return new Date(d + 'T12:00:00').toLocaleDateString('fr-FR', {
      weekday: 'short', day: 'numeric', month: 'short',
    })
  }

  function monthName(m) {
    return months.find(x => x.v === m)?.l || ''
  }

  function typeLabel(t) {
    return typeChoices.find(x => x.value === t)?.label || (t || '—')
  }

  function typeBadgeClass(t) {
    const map = {
      TRAVAILLE: 'bg-primary',
      CP: 'bg-warning text-dark',
      DEMI_CP_MATIN: 'bg-warning text-dark',
      DEMI_CP_APREM: 'bg-warning text-dark',
      RTT: 'bg-info text-dark',
      RECUP: 'bg-success',
      DEMI_RECUP: 'bg-success',
      FORMATION: 'bg-secondary',
      FERIE: 'bg-light text-dark border',
    }
    return map[t] || 'bg-light text-dark'
  }

  function ecartBadgeClass(e) {
    const v = parseFloat(e)
    if (v > 0.01) return 'badge-ecart-pos'
    if (v < -0.01) return 'badge-ecart-neg'
    return 'badge-ecart-zero'
  }

  return {
    formatHours, formatDate, formatDateLong, formatDayName,
    monthName, typeLabel, typeBadgeClass, ecartBadgeClass,
  }
}
