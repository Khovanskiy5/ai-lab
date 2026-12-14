<script setup lang="ts">
import { computed, ref } from "vue";

import type { Metric, Row } from "../../model/comparison";
import { loss as fmt } from "../../model/numbers";
import { STEPS } from "../../model/plot";
import ComparisonGraph from "./comparison-graph.vue";

const metric = defineModel<Metric>({ required: true });
const { rows, best } = defineProps<{
    /** Варианты, выбранные для сравнения. */
    rows: Row[];
    /** Шаг минимума ошибки базовой модели. */
    best: number;
}>();
const step = ref<number>(STEPS);
const hover = ref<number>();
const index = computed(() => hover.value ?? step.value);
const graph = computed(() => rows.filter((row) => row.key !== "early"));
const early = computed(() => rows.find((row) => row.key === "early"));
function validation(): void {
    metric.value = "validation";
}
function train(): void {
    metric.value = "train";
}
function start(): void {
    step.value = 0;
}
function minimum(): void {
    step.value = best;
}
function end(): void {
    step.value = STEPS;
}
</script>

<template>
    <div class="row between">
        <b>{{ metric === "validation" ? "Проверочная ошибка" : "Учебная ошибка" }} по шагам</b>
        <div class="row">
            <button type="button" :aria-pressed="metric === 'validation'" @click="validation">
                Проверка</button
            ><button type="button" :aria-pressed="metric === 'train'" @click="train">
                Обучение
            </button>
        </div>
    </div>
    <div class="layout">
        <div>
            <ComparisonGraph
                v-model:step="step"
                v-model:hover="hover"
                :rows="rows"
                :metric="metric"
            />
            <input v-model.number="step" type="range" min="0" max="50" aria-label="Шаг сравнения" />
        </div>
        <aside>
            <b>Шаг {{ index }} из 50</b>
            <div v-for="r in graph" :key="r.key" class="legend">
                <svg width="34" height="12" aria-hidden="true">
                    <line
                        :class="r.key"
                        y1="6"
                        x2="34"
                        y2="6"
                        stroke="currentColor"
                        stroke-width="3"
                    />
                </svg>
                <span>{{ r.label }}</span
                ><b>{{ fmt(r.history[index]?.[metric] ?? 0) }}</b>
            </div>
            <div v-if="early" class="checkpoint">
                ◇ Ранняя остановка:
                {{ early.history.length - 1 < 50 ? "остановились" : "дошли до лимита" }} на шаге
                {{ early.history.length - 1 }}, взяли веса с шага {{ early.selected }}. Ошибка:
                {{ fmt(early.final[metric]) }}.
            </div>
        </aside>
    </div>
    <div class="row">
        <button type="button" @click="start">До обучения</button
        ><button type="button" @click="minimum">Минимум базы · {{ best }}</button
        ><button type="button" @click="end">Конец · 50</button>
    </div>
</template>

<style scoped src="../../styles/variants.css"></style>
<style scoped>
.base {
    color: var(--color-bar);
}

.layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(270px, 30%);
    gap: 20px;
    align-items: center;
    margin: 14px 0;
}
input[type="range"] {
    display: block;
    width: 88.6%;
    margin: 0 0 0 6.5%;
}
aside {
    border: 1px solid var(--color-edge);
    border-radius: 10px;
    padding: 14px;
}
.legend {
    display: grid;
    grid-template-columns: 34px 1fr auto;
    align-items: center;
    gap: 10px;
    margin-top: 8px;
    font-size: 14px;
}
.checkpoint {
    border-top: 1px solid var(--color-edge);
    margin-top: 12px;
    padding-top: 10px;
    font-size: 14px;
}
@media (max-width: 850px) {
    .layout {
        grid-template-columns: 1fr;
    }
}
@media (forced-colors: active) {
    line {
        stroke: CanvasText;
    }
}
</style>
