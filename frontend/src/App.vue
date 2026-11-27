<template>
  <div class="min-h-screen flex flex-col bg-slate-50">
    <!-- Top Navbar -->
    <header class="bg-slate-900 text-white border-b border-slate-800 sticky top-0 z-30">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <div class="w-9 h-9 rounded-xl bg-amber-400 text-slate-950 font-black flex items-center justify-center text-lg">
            ☀
          </div>
          <div>
            <h1 class="font-bold text-sm sm:text-base leading-tight">Solar Panel Site Analyzer</h1>
            <p class="text-[11px] text-slate-400 hidden sm:block">Spatial Suitability &amp; Renewable Asset Intelligence</p>
          </div>
        </div>

        <nav class="flex items-center gap-1 bg-slate-800 p-1 rounded-xl">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            @click="activeTab = tab.id"
            class="px-3 py-1.5 rounded-lg text-xs font-semibold transition"
            :class="activeTab === tab.id ? 'bg-emerald-500 text-white' : 'text-slate-300 hover:text-white'"
          >
            {{ tab.label }}
          </button>
        </nav>

        <div class="hidden md:flex items-center gap-2">
          <a
            :href="exportUrl('csv')"
            class="text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 font-medium"
          >
            Export CSV
          </a>
          <a
            :href="exportUrl('json')"
            class="text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 font-medium"
          >
            Export JSON
          </a>
        </div>
      </div>
    </header>

    <!-- Main Content -->
    <main class="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-4">
      <div v-if="errorMsg" class="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
        {{ errorMsg }}
      </div>

      <MapExplorer
        v-if="activeTab === 'map'"
        :sites="sites"
        :weights="weights"
        :recalculating="recalculating"
        :focus-site-id="focusSiteId"
        @filter-change="handleFilterChange"
        @select-site="openSiteDetail"
        @recalculate="handleRecalculate"
      />

      <AnalyticsDashboard
        v-else-if="activeTab === 'dashboard'"
        :stats="statistics"
        @inspect-site="jumpToSiteOnMap"
      />

      <SiteComparison
        v-else-if="activeTab === 'compare'"
        :sites="sites"
      />
    </main>

    <SiteDetailDrawer :site="selectedSite" @close="selectedSite = null" />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { siteApi } from './api/client'
import MapExplorer from './components/MapExplorer.vue'
import AnalyticsDashboard from './components/AnalyticsDashboard.vue'
import SiteComparison from './components/SiteComparison.vue'
import SiteDetailDrawer from './components/SiteDetailDrawer.vue'

const tabs = [
  { id: 'map', label: 'Map Explorer' },
  { id: 'dashboard', label: 'Analytics' },
  { id: 'compare', label: 'Compare' },
]

const activeTab = ref('map')
const sites = ref([])
const statistics = ref(null)
const selectedSite = ref(null)
const focusSiteId = ref(null)
const recalculating = ref(false)
const errorMsg = ref('')

const filters = reactive({
  search: '',
  min_score: 0,
  land_type: '',
})

const weights = reactive({
  solar: 0.35,
  area: 0.25,
  grid: 0.2,
  slope: 0.15,
  infrastructure: 0.05,
})

async function loadData() {
  errorMsg.value = ''
  try {
    const [sitesRes, statsRes, weightsRes] = await Promise.all([
      siteApi.getSites({ ...filters, limit: 200 }),
      siteApi.getStatistics(),
      siteApi.getWeights(),
    ])
    sites.value = sitesRes.items
    statistics.value = statsRes
    Object.assign(weights, weightsRes)
  } catch (err) {
    errorMsg.value = 'Unable to connect to the backend API. Ensure FastAPI and MySQL are running.'
    console.error(err)
  }
}

async function handleFilterChange(newFilters) {
  Object.assign(filters, newFilters)
  try {
    const res = await siteApi.getSites({ ...filters, limit: 200 })
    sites.value = res.items
  } catch (err) {
    console.error(err)
  }
}

async function openSiteDetail(siteId) {
  try {
    selectedSite.value = await siteApi.getSiteDetail(siteId)
  } catch (err) {
    console.error(err)
  }
}

async function handleRecalculate(newWeights) {
  recalculating.value = true
  try {
    await siteApi.recalculate(newWeights)
    await loadData()
    if (selectedSite.value) {
      await openSiteDetail(selectedSite.value.site_id)
    }
  } catch (err) {
    errorMsg.value = err.response?.data?.detail || 'Failed to recalculate scores.'
  } finally {
    recalculating.value = false
  }
}

function jumpToSiteOnMap(siteId) {
  activeTab.value = 'map'
  focusSiteId.value = siteId
  openSiteDetail(siteId)
}

function exportUrl(format) {
  return siteApi.getExportUrl(format, filters)
}

onMounted(loadData)
</script>
