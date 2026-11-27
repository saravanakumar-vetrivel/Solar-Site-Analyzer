<template>
  <div v-if="open" class="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
    <div class="bg-white rounded-2xl shadow-xl max-w-lg w-full overflow-hidden">
      <div class="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
        <h3 class="font-bold text-slate-900">Analyze Custom Site Location</h3>
        <button @click="$emit('close')" class="text-slate-400 hover:text-slate-700 text-xl">&times;</button>
      </div>
      <form @submit.prevent="submit" class="p-5 space-y-3 text-sm">
        <div>
          <label class="block text-xs font-medium text-slate-600 mb-1">Site Name</label>
          <input v-model="form.site_name" type="text" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-medium text-slate-600 mb-1">Latitude</label>
            <input v-model.number="form.latitude" type="number" step="0.0001" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-600 mb-1">Longitude</label>
            <input v-model.number="form.longitude" type="number" step="0.0001" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-600 mb-1">Solar Irradiance (kWh/m²/d)</label>
            <input v-model.number="form.solar_irradiance_kwh" type="number" step="0.1" min="0" max="10" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-600 mb-1">Area (m²)</label>
            <input v-model.number="form.area_sqm" type="number" step="1000" min="1000" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-600 mb-1">Grid Distance (km)</label>
            <input v-model.number="form.grid_distance_km" type="number" step="0.1" min="0" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-600 mb-1">Terrain Slope (°)</label>
            <input v-model.number="form.slope_degrees" type="number" step="0.1" min="0" max="60" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
          </div>
          <div class="col-span-2">
            <label class="block text-xs font-medium text-slate-600 mb-1">Road Distance (km)</label>
            <input v-model.number="form.road_distance_km" type="number" step="0.1" min="0" required class="w-full rounded-lg border border-slate-300 px-3 py-1.5" />
          </div>
        </div>

        <div v-if="result" class="mt-3 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200">
          <div class="flex items-center justify-between">
            <span class="font-semibold text-emerald-900">{{ result.category }} Suitability</span>
            <span class="text-2xl font-extrabold text-emerald-700">{{ result.scores.total_suitability_score.toFixed(1) }}/100</span>
          </div>
          <p class="text-xs text-emerald-800 mt-1">
            Est. Capacity: <strong>{{ result.estimated_capacity_mw }} MW</strong> •
            Solar: {{ result.scores.solar_irradiance_score }} | Area: {{ result.scores.area_score }} |
            Grid: {{ result.scores.grid_distance_score }} | Slope: {{ result.scores.slope_score }} | Road: {{ result.scores.infrastructure_score }}
          </p>
        </div>

        <div class="flex justify-end gap-2 pt-2">
          <button type="button" @click="$emit('close')" class="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50">Close</button>
          <button type="submit" :disabled="loading" class="px-4 py-2 rounded-lg bg-emerald-600 text-white font-semibold hover:bg-emerald-700 disabled:opacity-50">
            {{ loading ? 'Calculating...' : 'Evaluate Site' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { siteApi } from '../api/client'

const props = defineProps({
  open: Boolean,
  initialLat: { type: Number, default: 11.0168 },
  initialLng: { type: Number, default: 76.9558 },
})
defineEmits(['close'])

const form = reactive({
  site_name: 'Custom Solar Candidate',
  latitude: props.initialLat,
  longitude: props.initialLng,
  solar_irradiance_kwh: 5.8,
  area_sqm: 55000,
  grid_distance_km: 2.0,
  slope_degrees: 3.0,
  road_distance_km: 0.8,
})

watch(
  () => [props.initialLat, props.initialLng],
  ([lat, lng]) => {
    form.latitude = Number(lat.toFixed(4))
    form.longitude = Number(lng.toFixed(4))
    result.value = null
  }
)

const loading = ref(false)
const result = ref(null)

async function submit() {
  loading.value = true
  try {
    result.value = await siteApi.analyzeCustomArea({ ...form })
  } finally {
    loading.value = false
  }
}
</script>
