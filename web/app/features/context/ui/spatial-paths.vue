<script setup lang="ts">
import { computed, ref } from "vue";

import { percent } from "../../../contracts/trace";
import type { Paths } from "../model/context";
import { caption, fixed, signed } from "../model/numbers";
import { camera, limit, tilt } from "../model/spatial";
import SpatialScene from "./spatial-scene.vue";

const step = defineModel<number>({ required: true });
const { paths } = defineProps<{
    /** Совместные проекции последней позиции для двух контекстов. */
    paths: Paths;
}>();
const mode = ref<"pca" | "umap">("pca");
const view = ref(camera());
const visible = ref("both");
const current = computed(() => paths.steps[step.value]);
const distance = computed(() => paths.distances[step.value] ?? 0);
const change = computed(() => distance.value - (paths.distances[step.value - 1] ?? distance.value));
function reset(): void {
    view.value = camera();
}
</script>
<template>
    <div class="row between">
        <h3>Траектории в 3D · {{ caption(step) }}</h3>
        <label
            >Пути
            <select v-model="visible">
                <option value="both">A и B</option>
                <option value="a">Только A</option>
                <option value="b">Только B</option>
            </select>
        </label>
        <label
            >Проекция
            <select v-model="mode">
                <option value="pca">PCA</option>
                <option value="umap">UMAP · учебный</option>
            </select>
        </label>
    </div>
    <p v-if="mode === 'pca'">
        Три общие оси PCA сохраняют {{ percent(paths.retained) }} разброса нормированных векторов.
        Это направления наибольшего разброса, а не названия смыслов.
    </p>
    <p v-else>
        Учебный UMAP: 8 соседей, старт с PCA, 100 шагов по всем парам при a = b = 1. Сравнивайте
        соседство, а не расстояния или направления на экране. Доли дисперсии здесь нет.
    </p>
    <div class="columns charts">
        <SpatialScene
            v-model="view"
            :visible="visible"
            :space="paths[mode]"
            :step="step"
            :has-axes="mode === 'pca'"
        />
        <div v-if="current">
            <div class="readout" role="status">
                <b>В исходных {{ paths.width }} координатах</b>
                <div>Расстояние A–B: {{ fixed(distance) }} · угол {{ fixed(current.angle) }}°</div>
                <div v-if="step">Изменение расстояния за слой: {{ signed(change) }}</div>
                <div class="row key a">A · длина {{ fixed(current.length_a) }}</div>
                <div class="row key b">B · длина {{ fixed(current.length_b) }}</div>
            </div>
            <p>
                Потяните рисунок для поворота. Бледный участок — слои после выбранного. Если пути
                накладываются, покажите их по очереди.
            </p>
            <label
                >Слой {{ step
                }}<input v-model.number="step" type="range" min="0" :max="paths.steps.length - 1"
            /></label>
            <label
                >Поворот {{ view.yaw }}°<input
                    v-model.number="view.yaw"
                    type="range"
                    :min="-limit"
                    :max="limit"
            /></label>
            <label
                >Наклон {{ view.pitch }}°<input
                    v-model.number="view.pitch"
                    type="range"
                    :min="-tilt"
                    :max="tilt"
            /></label>
            <label
                >Масштаб ×{{ fixed(view.zoom)
                }}<input v-model.number="view.zoom" type="range" min="0.5" max="6" step="0.1"
            /></label>
            <button type="button" @click="reset">Сбросить ракурс</button>
        </div>
    </div>
</template>
<style scoped src="../styles/columns.css"></style>
<style scoped src="../styles/readout.css"></style>
<style scoped src="../styles/paths.css"></style>
<style scoped>
.charts label {
    display: grid;
    grid-template-columns: minmax(7rem, auto) minmax(0, 1fr);
    gap: 0.5rem;
    margin-block: 0.75rem;
}
</style>
