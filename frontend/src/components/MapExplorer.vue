<template>
  <div class="grid grid-cols-1 lg:grid-cols-12 gap-4 h-[calc(100vh-8.5rem)] min-h-[580px]">
    <!-- Left Sidebar: Filters & Weights -->
    <div class="lg:col-span-4 xl:col-span-3 bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col overflow-hidden">
      <div class="p-4 border-b border-slate-200 space-y-3">
        <div class="flex items-center justify-between">
          <h2 class="font-bold text-slate-800 text-sm">Filters & Controls</h2>
          <span class="text-xs font-medium text-slate-500">{{ sites.length }} sites</span>
        </div>

        <input
          v-model="localFilters.search"
          @input="emitFilters"
          type="text"
          placeholder="Search site name..."
          class="w-full text-sm rounded-lg border border-slate-300 px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-emerald-500"
        />

        <div class="grid grid-cols-2 gap-2">
          <div>
            <label class="text-[11px] font-medium text-slate-500">Min Score: {{ localFilters.min_score }}</label>
            <input v-model.number="localFilters.min_score" @change="emitFilters" type="range" min="0" max="100" class="w-full accent-emerald-600" />
          </div>
          <div>
            <label class="text-[11px] font-medium text-slate-500">Land Type</label>
            <select v-model="localFilters.land_type" @change="emitFilters" class="w-full text-xs rounded-lg border border-slate-300 px-2 py-1.5">
              <option value="">All Types</option>
              <option v-for="lt in landTypes" :key="lt" :value="lt">{{ lt }}</option>
            </select>
          </div>
        </div>
      </div>

      <!-- Weight Recalculation Panel -->
      <div class="p-4 border-b border-slate-200 bg-slate-50/70 space-y-2.5">
        <div class="flex items-center justify-between">
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-600">Scoring Weights</h3>
          <span
            class="text-xs font-bold px-2 py-0.5 rounded-full"
            :class="weightsValid ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'"
          >
            Sum: {{ (weightSum * 100).toFixed(0) }}%
          </span>
        </div>

        <div v-for="item in weightFields" :key="item.key" class="space-y-0.5">
          <div class="flex justify-between text-xs">
            <span class="text-slate-600">{{ item.label }}</span>
            <span class="font-semibold text-slate-800">{{ (localWeights[item.key] * 100).toFixed(0) }}%</span>
          </div>
          <input
            v-model.number="localWeights[item.key]"
            type="range"
            min="0"
            max="1"
            step="0.05"
            class="w-full h-1.5 accent-amber-500"
          />
        </div>

        <div class="flex gap-2 pt-1">
          <button
            @click="resetWeights"
            class="flex-1 text-xs py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-100 font-medium"
          >
            Reset
          </button>
          <button
            @click="applyWeights"
            :disabled="!weightsValid || recalculating"
            class="flex-1 text-xs py-1.5 rounded-lg bg-slate-900 text-white hover:bg-slate-800 font-semibold disabled:opacity-40"
          >
            {{ recalculating ? 'Updating...' : 'Recalculate' }}
          </button>
        </div>
      </div>

      <!-- Site List -->
      <div class="flex-1 overflow-y-auto divide-y divide-slate-100">
        <button
          v-for="s in sites"
          :key="s.site_id"
          @click="focusSite(s)"
          class="w-full text-left px-4 py-2.5 hover:bg-emerald-50/60 transition flex items-center justify-between gap-2"
        >
          <div class="min-w-0">
            <div class="text-sm font-semibold text-slate-800 truncate">{{ s.site_name }}</div>
            <div class="text-xs text-slate-500">{{ s.land_type }} • {{ s.estimated_capacity_mw }} MW</div>
          </div>
          <span
            class="text-xs font-bold px-2 py-1 rounded-lg shrink-0"
            :style="{ backgroundColor: scoreColor(s.total_suitability_score) + '20', color: scoreColor(s.total_suitability_score) }"
          >
            {{ s.total_suitability_score.toFixed(1) }}
          </span>
        </button>
      </div>
    </div>

    <!-- Right Map Area -->
    <div class="lg:col-span-8 xl:col-span-9 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden relative flex flex-col">
      <div class="px-4 py-2.5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 bg-white">
        <div class="flex items-center gap-3 text-xs">
          <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block"></span> 80+ Excellent</span>
          <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full bg-sky-500 inline-block"></span> 60-79 Good</span>
          <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block"></span> 40-59 Fair</span>
          <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block"></span> &lt;40 Poor</span>
        </div>
        <button
          @click="openCustomModal(11.08, 77.19)"
          class="text-xs px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-semibold hover:bg-emerald-700"
        >
          + Analyze Custom Point
        </button>
      </div>
      <div ref="mapContainer" class="flex-1 w-full"></div>
    </div>

    <CustomAreaModal
      :open="customModalOpen"
      :initial-lat="customLat"
      :initial-lng="customLng"
      @close="customModalOpen = false"
    />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import L from 'leaflet'
import CustomAreaModal from './CustomAreaModal.vue'

const props = defineProps({
  sites: { type: Array, default: () => [] },
  weights: { type: Object, required: true },
  recalculating: { type: Boolean, default: false },
  focusSiteId: { type: Number, default: null },
})

const emit = defineEmits(['filter-change', 'select-site', 'recalculate'])

const mapContainer = ref(null)
let map = null
let markersLayer = null

const customModalOpen = ref(false)
const customLat = ref(11.08)
const customLng = ref(77.19)

const landTypes = [
  'Agricultural',
  'Industrial',
  'Open Land',
  'Mixed Use',
  'Near Water Body',
  'Hilly',
  'Wasteland',
  'Forest Adjacent',
  'Peri-Urban',
]

const localFilters = reactive({
  search: '',
  min_score: 0,
  land_type: '',
})

const weightFields = [
  { key: 'solar', label: 'Solar Irradiance' },
  { key: 'area', label: 'Land Area' },
  { key: 'grid', label: 'Grid Proximity' },
  { key: 'slope', label: 'Terrain Slope' },
  { key: 'infrastructure', label: 'Road Access' },
]

const localWeights = reactive({ ...props.weights })

watch(
  () => props.weights,
  (w) => Object.assign(localWeights, w),
  { deep: true }
)

const weightSum = computed(
  () =>
    localWeights.solar +
    localWeights.area +
    localWeights.grid +
    localWeights.slope +
    localWeights.infrastructure
)
const weightsValid = computed(() => Math.abs(weightSum.value - 1.0) <= 0.005)

function scoreColor(score) {
  if (score >= 80) return '#10b981'
  if (score >= 60) return '#0ea5e9'
  if (score >= 40) return '#f59e0b'
  return '#f43f5e'
}

function emitFilters() {
  emit('filter-change', { ...localFilters })
}

function resetWeights() {
  Object.assign(localWeights, {
    solar: 0.35,
    area: 0.25,
    grid: 0.2,
    slope: 0.15,
    infrastructure: 0.05,
  })
}

function applyWeights() {
  if (!weightsValid.value) return
  emit('recalculate', {
    solar: Number(localWeights.solar.toFixed(3)),
    area: Number(localWeights.area.toFixed(3)),
    grid: Number(localWeights.grid.toFixed(3)),
    slope: Number(localWeights.slope.toFixed(3)),
    infrastructure: Number(localWeights.infrastructure.toFixed(3)),
  })
}

function openCustomModal(lat, lng) {
  customLat.value = lat
  customLng.value = lng
  customModalOpen.value = true
}

function renderMarkers() {
  if (!map || !markersLayer) return
  markersLayer.clearLayers()

  props.sites.forEach((site) => {
    const color = scoreColor(site.total_suitability_score)
    const radius = Math.max(7, Math.min(16, Math.sqrt(site.area_sqm) / 22))
    const marker = L.circleMarker([site.latitude, site.longitude], {
      radius,
      fillColor: color,
      color: '#ffffff',
      weight: 2,
      opacity: 1,
      fillOpacity: 0.88,
    })

    marker.bindTooltip(
      `<div style="font-size:12px;"><strong>${site.site_name}</strong><br/>Score: <b>${site.total_suitability_score.toFixed(
        1
      )}</b> (${site.category})<br/>${site.land_type} • ${site.estimated_capacity_mw} MW</div>`,
      { direction: 'top' }
    )

    marker.on('click', () => emit('select-site', site.site_id))
    marker.addTo(markersLayer)
  })
}

function focusSite(site) {
  if (map) {
    map.flyTo([site.latitude, site.longitude], 12, { duration: 0.7 })
  }
  emit('select-site', site.site_id)
}

watch(() => props.sites, renderMarkers, { deep: true })

watch(
  () => props.focusSiteId,
  (id) => {
    if (!id) return
    const target = props.sites.find((s) => s.site_id === id)
    if (target && map) {
      map.flyTo([target.latitude, target.longitude], 12, { duration: 0.7 })
    }
  }
)

onMounted(() => {
  map = L.map(mapContainer.value).setView([11.08, 77.19], 9)
  const osm = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
  })
  const satellite = L.tileLayer(
    'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    { attribution: 'Tiles &copy; Esri' }
  )
  osm.addTo(map)
  L.control.layers({ 'Street Map': osm, Satellite: satellite }).addTo(map)

  markersLayer = L.layerGroup().addTo(map)

  map.on('contextmenu', (e) => {
    openCustomModal(e.latlng.lat, e.latlng.lng)
  })

  renderMarkers()
})

onBeforeUnmount(() => {
  if (map) map.remove()
})
</script>
